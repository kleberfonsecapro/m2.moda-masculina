import json
import urllib.error
from decimal import Decimal
from io import BytesIO
from unittest.mock import patch

from catalog.models import Category, Product, Variant
from django.contrib.auth.models import User
from django.core.cache import cache
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings

from .forms import OrderCreateForm
from .models import Order, OrderItem
from .signals import build_order_message, mask_cpf, send_order_notification


def get_test_image():
    from PIL import Image
    img = Image.new('RGB', (100, 100), color='red')
    buf = BytesIO()
    img.save(buf, 'JPEG')
    return SimpleUploadedFile('test.jpg', buf.getvalue(), content_type='image/jpeg')


class OrderCreateFormTest(TestCase):
    def test_zip_code_comes_before_address(self):
        form = OrderCreateForm()
        fields = list(form.fields.keys())
        self.assertEqual(fields.index('zip_code'), fields.index('phone') + 1)
        self.assertLess(fields.index('zip_code'), fields.index('address'))
        self.assertEqual(fields, ['full_name', 'email', 'phone', 'zip_code', 'address', 'city', 'state'])


class OrderModelTest(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username='teste', password='123')
        self.order = Order.objects.create(
            user=self.user,
            full_name='João Silva',
            email='joao@email.com',
            phone='11999999999',
            address='Rua A, 123',
            city='São Paulo',
            state='SP',
            zip_code='01001-001',
        )

    def test_order_str(self):
        self.assertIn('Pedido #', str(self.order))
        self.assertIn('teste', str(self.order))

    def test_order_default_status_is_pending(self):
        self.assertEqual(self.order.status, 'pending')

    def test_order_total_without_items(self):
        self.assertEqual(self.order.total, 0)

    def test_order_total_with_items(self):
        category = Category.objects.create(name='Camisas', slug='camisas')
        product = Product.objects.create(
            category=category, name='Camisa', slug='camisa',
            description='Desc', price=Decimal('100.00'), stock=5,
            image=get_test_image(),
        )
        OrderItem.objects.create(
            order=self.order, product=product,
            price=Decimal('100.00'), quantity=2,
        )
        self.assertEqual(self.order.total, Decimal('200.00'))

    def test_order_allows_anonymous_user(self):
        order = Order.objects.create(
            user=None,
            full_name='Cliente Anônimo',
            email='anon@email.com',
            phone='11999999999',
            address='Rua A, 123',
            city='São Paulo',
            state='SP',
            zip_code='01001-001',
        )
        self.assertIsNone(order.user)


class OrderItemModelTest(TestCase):
    def setUp(self):
        user = User.objects.create_user(username='teste', password='123')
        order = Order.objects.create(
            user=user, full_name='João', email='joao@email.com',
            phone='11999999999', address='Rua A', city='SP',
            state='SP', zip_code='01001-001',
        )
        category = Category.objects.create(name='Camisas', slug='camisas')
        product = Product.objects.create(
            category=category, name='Camisa', slug='camisa',
            description='Desc', price=Decimal('100.00'), stock=5,
            image=get_test_image(),
        )
        self.item = OrderItem.objects.create(
            order=order, product=product,
            price=Decimal('100.00'), quantity=3,
        )

    def test_order_item_str(self):
        self.assertEqual(str(self.item), '3x Camisa')

    def test_order_item_total(self):
        self.assertEqual(self.item.total, Decimal('300.00'))


class OrderDetailViewTest(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username='teste', password='123')
        self.order = Order.objects.create(
            user=self.user, full_name='João', email='joao@email.com',
            phone='11999999999', address='Rua A', city='SP',
            state='SP', zip_code='01001-001',
        )

    def test_order_detail_requires_login(self):
        response = self.client.get(f'/orders/{self.order.id}/')
        self.assertEqual(response.status_code, 302)

    def test_order_detail_redirects_to_sales_login_when_anonymous(self):
        response = self.client.get(f'/orders/{self.order.id}/')
        self.assertRedirects(response, f'/vendas/entrar/?next=/orders/{self.order.id}/')

    def test_order_detail_shows_correct_order(self):
        self.client.login(username='teste', password='123')
        response = self.client.get(f'/orders/{self.order.id}/')
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'orders/order_detail.html')

    def test_order_detail_other_user_returns_404(self):
        other = User.objects.create_user(username='outro', password='123')
        other_order = Order.objects.create(
            user=other, full_name='Outro', email='outro@email.com',
            phone='11999999999', address='Rua B', city='SP',
            state='SP', zip_code='01001-001',
        )
        self.client.login(username='teste', password='123')
        response = self.client.get(f'/orders/{other_order.id}/')
        self.assertEqual(response.status_code, 404)


class WhatsAppNotificationTest(TestCase):
    def setUp(self):
        cache.clear()
        self.user = User.objects.create_user(username='vendedor', password='123')
        self.order = Order.objects.create(
            user=self.user,
            full_name='João Silva',
            email='joao@email.com',
            phone='65984167583',
            cpf='12345678900',
            address='Rua A, 123',
            city='Cuiabá',
            state='MT',
            zip_code='78000-000',
            payment_method='pix',
        )
        category = Category.objects.create(name='Camisas', slug='camisas')
        self.product = Product.objects.create(
            category=category, name='Camisa M2', slug='camisa-m2',
            description='Desc', price=Decimal('100.00'), stock=5,
            image=get_test_image(),
        )
        OrderItem.objects.create(
            order=self.order, product=self.product,
            price=Decimal('100.00'), quantity=2,
        )

    def test_mask_cpf(self):
        self.assertEqual(mask_cpf('12345678900'), '123.*****00')
        self.assertEqual(mask_cpf('123.456.789-00'), '123.*****00')
        self.assertEqual(mask_cpf(''), 'Não informado')

    def test_build_message_contains_sale_data(self):
        message = build_order_message(self.order)
        self.assertIn(f'NOVO PEDIDO #{self.order.id}', message)
        self.assertIn('João Silva', message)
        self.assertIn('Camisa M2', message)
        self.assertIn('2x Camisa M2', message)
        self.assertIn('R$ 200,00', message)
        self.assertIn('PIX', message)
        self.assertIn('123.*****00', message)
        self.assertNotIn('12345678900', message)

    def test_build_message_includes_variant_label(self):
        variant = Variant.objects.create(
            product=self.product, size='M', color='Azul', stock=3,
        )
        order = Order.objects.create(
            user=self.user, full_name='Cliente', email='c@e.com',
            phone='65999999999', address='Rua B', city='Cuiabá',
            state='MT', zip_code='78000-000',
        )
        OrderItem.objects.create(
            order=order, product=self.product, variant=variant,
            price=Decimal('100.00'), quantity=1,
        )
        message = build_order_message(order)
        self.assertIn('Camisa M2 (M / Azul)', message)
        self.assertNotIn('Camisa M2 - M / Azul', message)

    @override_settings(
        WHATSAPP_NOTIFY_ENABLED=True,
        WHATSAPP_SELLER_NUMBER='5565984167583',
        WHATSAPP_WEBHOOK_URL='https://example.test/hook',
        WHATSAPP_WEBHOOK_TOKEN='token',
    )
    def test_signal_posts_to_webhook_after_commit(self):
        with patch('orders.signals.urllib.request.urlopen') as urlopen:
            urlopen.return_value.__enter__.return_value.status = 200
            with self.captureOnCommitCallbacks(execute=True):
                order = Order.objects.create(
                    user=self.user, full_name='Cliente', email='c@e.com',
                    phone='65999999999', address='Rua B', city='Cuiabá',
                    state='MT', zip_code='78000-000',
                )

        urlopen.assert_called_once()
        request = urlopen.call_args.args[0]
        self.assertEqual(request.full_url, 'https://example.test/hook')
        payload = json.loads(request.data)
        self.assertEqual(payload['order_id'], order.id)
        self.assertEqual(payload['number'], '5565984167583')
        self.assertIn('NOVO PEDIDO', payload['message'])

    @override_settings(WHATSAPP_NOTIFY_ENABLED=False)
    def test_disabled_does_not_call_webhook(self):
        with (
            patch('orders.signals.urllib.request.urlopen') as urlopen,
            self.captureOnCommitCallbacks(execute=True),
        ):
            Order.objects.create(
                user=self.user, full_name='Cliente', email='c@e.com',
                phone='65999999999', address='Rua B', city='Cuiabá',
                state='MT', zip_code='78000-000',
            )
        urlopen.assert_not_called()

    @override_settings(WHATSAPP_WEBHOOK_URL='https://example.test/hook')
    def test_webhook_failure_is_swallowed(self):
        with (
            patch(
                'orders.signals.urllib.request.urlopen',
                side_effect=urllib.error.URLError('offline'),
            ),
            self.captureOnCommitCallbacks(execute=True),
        ):
            Order.objects.create(
                user=self.user, full_name='Cliente', email='c@e.com',
                phone='65999999999', address='Rua B', city='Cuiabá',
                state='MT', zip_code='78000-000',
            )
        # Se chegou aqui sem exceção, a falha de rede foi contida.

    @override_settings(WHATSAPP_WEBHOOK_URL='https://example.test/hook')
    def test_duplicate_send_is_skipped(self):
        with patch('orders.signals.urllib.request.urlopen') as urlopen:
            urlopen.return_value.__enter__.return_value.status = 200
            send_order_notification(self.order)
            send_order_notification(self.order)
        self.assertEqual(urlopen.call_count, 1)
