"""Notificação de novos pedidos por WhatsApp.

O checkout do site (`store_checkout`) e o PDV (`sales_checkout`) criam `Order`
em pontos diferentes; um receiver de `post_save` cobre os dois fluxos sem
alterar a lógica de negócio. O envio real acontece após o commit da transação
(`transaction.on_commit`), então um pedido que sofre rollback não é notificado.

Sem `WHATSAPP_WEBHOOK_URL` configurado, o módulo apenas registra o link
`wa.me` no log — nenhum serviço externo é chamado. Com a URL configurada, o
resumo é enviado em JSON para o gateway (n8n/Zapier/WhatsApp Business API).

Segurança:
- CPF é sempre mascarado (LGPD/minimização de dados).
- Campos de texto são limpos (caracteres de controle removidos) e truncados.
- O envio nunca propaga exceção: falha de rede não pode derrubar o checkout.
"""

import json
import logging
import re
import urllib.error
import urllib.parse
import urllib.request
from decimal import Decimal, InvalidOperation

from django.conf import settings
from django.core.cache import cache
from django.db import transaction
from django.db.models import Prefetch
from django.db.models.signals import post_save
from django.dispatch import receiver
from django.utils import timezone

from orders.models import Order, OrderItem

logger = logging.getLogger('whatsapp')

# Caracteres de controle não têm lugar em uma mensagem e podem quebrar o
# payload/URL do gateway.
_CONTROL_CHARS = re.compile(r'[\x00-\x1f\x7f]')
_MAX_MESSAGE_LEN = 4000


def _clean(value, max_length=200):
    """Normaliza um campo textual vindo do banco/cliente."""
    text = '' if value is None else str(value)
    text = _CONTROL_CHARS.sub(' ', text)
    text = ' '.join(text.split())
    return text[:max_length]


def mask_cpf(cpf):
    """Mascara o CPF, preservando apenas os 3 primeiros e os 2 últimos dígitos."""
    digits = re.sub(r'\D', '', cpf or '')
    if len(digits) != 11:
        return 'Não informado' if not (cpf or '').strip() else _clean(cpf, 14)
    return f'{digits[:3]}.*****{digits[-2:]}'


def _format_money(value):
    try:
        amount = Decimal(value)
    except (InvalidOperation, TypeError, ValueError):
        return 'R$ 0,00'
    return f'R$ {amount:.2f}'.replace('.', ',')


def _channel(order):
    return 'PDV (balcão)' if order.user_id else 'Loja online'


def _variant_label(item):
    variant = item.variant
    if variant is None:
        return ''
    parts = [_clean(variant.size, 20), _clean(variant.color, 50)]
    label = ' / '.join(part for part in parts if part)
    return f' ({label})' if label else ''


def build_order_message(order):
    """Monta o resumo textual da venda enviado ao vendedor."""
    items = list(order.items.all())
    item_lines = [
        f'- {item.quantity}x {_clean(item.product.name, 120)}'
        f'{_variant_label(item)}'
        f' | unit. {_format_money(item.price)}'
        f' | total {_format_money(item.total)}'
        for item in items
    ]
    items_text = '\n'.join(item_lines) if item_lines else '- (sem itens)'

    created = timezone.localtime(order.created_at).strftime('%d/%m/%Y %H:%M')
    shipping_label = _clean(order.shipping_method, 100) or 'não informado'
    lines = [
        f'🛒 *NOVO PEDIDO #{order.id}*',
        f'Canal: {_channel(order)}',
        f'Data: {created}',
        '',
        '*Cliente*',
        f'Nome: {_clean(order.full_name, 100)}',
        f'Telefone: {_clean(order.phone, 20)}',
        f'E-mail: {_clean(order.email, 120)}',
        f'CPF: {mask_cpf(order.cpf)}',
        '',
        '*Entrega*',
        f'Endereço: {_clean(order.address, 200)}',
        f'Cidade/UF: {_clean(order.city, 100)} / {_clean(order.state, 50)}',
        f'CEP: {_clean(order.zip_code, 10)}',
        f'Frete: {shipping_label} — {_format_money(order.shipping_cost)}',
        '',
        '*Itens*',
        items_text,
        '',
        f'*Total: {_format_money(order.total)}*',
        f'Pagamento: {order.get_payment_method_display()}',
        f'Status: {order.get_status_display()}',
    ]
    return '\n'.join(lines)[:_MAX_MESSAGE_LEN]


def build_wa_me_url(number, message):
    return f'https://wa.me/{number}?text={urllib.parse.quote(message, safe="")}'


def _post_webhook(url, token, payload):
    data = json.dumps(payload).encode('utf-8')
    headers = {'Content-Type': 'application/json'}
    if token:
        headers['Authorization'] = f'Bearer {token}'
    request = urllib.request.Request(url, data=data, method='POST', headers=headers)
    timeout = getattr(settings, 'WHATSAPP_WEBHOOK_TIMEOUT', 5)
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return response.status


def send_order_notification(order):
    """Envia (ou registra) o resumo do pedido. Nunca levanta exceção."""
    if not getattr(settings, 'WHATSAPP_NOTIFY_ENABLED', True):
        return

    # Deduplicação best-effort: uma notificação por pedido. `add` é atômico no
    # cache; se outra thread já registrou, não reenvia.
    cache_key = f'whatsapp_notify_sent:{order.pk}'
    if not cache.add(cache_key, True, timeout=60 * 60 * 24):
        return

    number = getattr(settings, 'WHATSAPP_SELLER_NUMBER', '') or '5565984167583'
    message = build_order_message(order)
    wa_url = build_wa_me_url(number, message)

    # A URL contém PII (nome, telefone, endereço). Em produção o log guarda só
    # o identificador; a URL completa só sai quando WHATSAPP_LOG_WA_URL=True.
    if getattr(settings, 'WHATSAPP_LOG_WA_URL', False):
        logger.info('Pedido #%s: WhatsApp do vendedor (%s): %s', order.pk, number, wa_url)
    else:
        logger.info('Pedido #%s: notificação WhatsApp preparada para %s', order.pk, number)

    webhook = getattr(settings, 'WHATSAPP_WEBHOOK_URL', '')
    if not webhook:
        return

    payload = {
        'order_id': order.pk,
        'number': number,
        'message': message,
        'wa_url': wa_url,
        'total': str(order.total),
    }
    try:
        status = _post_webhook(
            webhook,
            getattr(settings, 'WHATSAPP_WEBHOOK_TOKEN', ''),
            payload,
        )
        logger.info('Pedido #%s: webhook WhatsApp respondeu HTTP %s', order.pk, status)
    except (urllib.error.URLError, OSError, ValueError) as exc:
        logger.error('Pedido #%s: falha no webhook WhatsApp: %s', order.pk, exc)


def _notify_order(order_id):
    try:
        order = Order.objects.prefetch_related(
            Prefetch('items', queryset=OrderItem.objects.select_related('product', 'variant'))
        ).get(pk=order_id)
    except Order.DoesNotExist:
        return
    send_order_notification(order)


@receiver(post_save, sender=Order)
def notify_order_created(sender, instance, created, **kwargs):
    if not created:
        return
    # Só notifica depois do commit: pedido com rollback não gera mensagem.
    transaction.on_commit(lambda order_id=instance.pk: _notify_order(order_id))
