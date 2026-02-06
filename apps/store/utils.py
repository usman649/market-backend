import datetime
import random
import string
from math import radians, cos, sin, sqrt, atan2, degrees
from django.utils import timezone
from datetime import timedelta
import calendar


def generate_promo_code(length=10):
    prefix = random.choice(string.ascii_uppercase) + random.choice(string.digits)
    characters = string.ascii_uppercase + string.digits
    suffix = ''.join(random.choice(characters) for i in range(length - 2))
    promo_code = prefix + suffix
    return promo_code


def price_with_discount_promocode(promocode, products_data, price=0):
    from .models import PromoCode, PromoCodeRule, Product
    promo_code = PromoCode.objects.filter(promocode=promocode, active=True).first()
    if not promo_code:
        return {'response': f"Invalid {promocode} promo code", 'ok': False}
    elif not promo_code.active or not (promo_code.start_date <= datetime.datetime.now().date() <= promo_code.end_date):
        return {'response': f"Invalid {promocode} promo code", 'ok': False}
    rules = PromoCodeRule.objects.filter(promocode=promo_code)

    if rules.exists():
        rule_product_ids = set(rules.values_list('product_id', flat=True))
        rule_category_ids = set(rules.values_list('category_id', flat=True))

        applicable_discount_amount = 0
        is_any_product_valid = False

        for item in products_data:
            product_val = item.get('product')
            p_id = product_val if isinstance(product_val, int) else getattr(product_val, 'id', None)
            p_obj = Product.objects.filter(id=p_id).first()
            if p_obj.discount_price == 0:
                item_price = p_obj.price if isinstance(p_obj, Product) else 0
            else:
                item_price = p_obj.discount_price if isinstance(p_obj, Product) else 0
            quantity = item.get('quantity', 1)
            total_item_price = item_price * quantity

            p_category_id = p_obj.category_id if p_obj else None

            if (p_id in rule_product_ids) or (p_category_id in rule_category_ids):
                is_any_product_valid = True
                applicable_discount_amount += (total_item_price * promo_code.discount) / 100

        if not is_any_product_valid:
            return {'response': "Promo code not applicable to these products", 'ok': False}

        final_price = max(0, price - applicable_discount_amount)
    else:
        final_price = max(0, price - (price * promo_code.discount / 100))


    return {
        'response': final_price,
        'ok': True,
        'data': promo_code
    }

def haversine(lat1, lon1, lat2, lon2):
    R = 6371.0  # Yer radiusi (kilometrlar)
    dlat = radians(lat2 - lat1)
    dlon = radians(lon2 - lon1)
    a = sin(dlat / 2) ** 2 + cos(radians(lat1)) * cos(radians(lat2)) * sin(dlon / 2) ** 2
    c = 2 * atan2(sqrt(a), sqrt(1 - a))
    distance = R * c
    return distance


def check_product_quantity(product, quantity):
    """
    :param product:
    :param quantity:
    :return: True or False
    Check whether the product is available in the requested quantity
    """
    from .models import Product
    return Product.objects.filter(id=product, available__gte=quantity, is_active=True).exists()


def check_product_by_quantity(products: list):
    """
    :param products:
    :return: True or False
    Check whether the product is available in the requested quantity
    """
    for product in products:
        product_id = product.get('product')
        quantity = product.get('quantity', 0)
        if product_id is None or quantity == 0:
            return False
        if check_product_quantity(product_id, quantity) is False:
            return False
    return True


def product_ordering(product_id: int, quantity: int):
    """
    :param product_id:
    :param quantity:
    :return: {"product_id":int,  "sale_price":int ,"total_price":int}
    subtracts the quantity from the product available and calculates the total price and sale price of the product
    """
    from .models import Product

    product = Product.objects.filter(id=product_id, is_active=True).first()

    if product is None:
        return {'error': "Product not found or is not active"}

    if product.available < quantity:
        return {'error': "Insufficient product quantity available"}
    product.available -= quantity
    product.save(update_fields=['available'])

    total_price = product.discount_price * quantity
    sale_price = (product.price - product.discount_price) * quantity
    return {'product_id': product_id, 'sale_price': sale_price, 'total_price': total_price,
            "discount_price": product.discount_price, 'price': product.price}


def create_product_for_xlsx(data):
    from openpyxl import load_workbook
    from .serializers import CreateProductSerializer
    from .models import Product, BasicProduct
    wb_object = load_workbook(f'media/xlsx_products/{data}')
    wb_active = wb_object.active
    max_row = wb_active.max_row
    while True:
        id_ = wb_active.cell(column=2, row=max_row).value
        if id_:
            break
        else:
            max_row -= 1
    valid_objects = []
    for row_ in range(2, max_row + 1):
        barcode = wb_active.cell(column=11, row=row_).value
        basic_product = BasicProduct.objects.filter(barcode=barcode, is_verified=True).last()
        if not basic_product:
            continue

        new_product = {
            'category': int(basic_product.category_id),
            'product': basic_product.id,
            'amount_type': basic_product.amount_type,
            'name': basic_product.name,
            'name_uz': basic_product.name_uz,
            'name_ru': basic_product.name_ru,
            'price': wb_active.cell(column=4, row=row_).value,
            'entry_price': wb_active.cell(column=5, row=row_).value,
            'discount_price': wb_active.cell(column=6, row=row_).value,
            'number_of_sales': wb_active.cell(column=7, row=row_).value,
            'available': wb_active.cell(column=8, row=row_).value,
            'discount': wb_active.cell(column=9, row=row_).value,
            'description': wb_active.cell(column=10, row=row_).value or '?',
            'barcode': wb_active.cell(column=11, row=row_).value
        }
        serializer = CreateProductSerializer(data=new_product)
        if serializer.is_valid():
            valid_objects.append(Product(**serializer.validated_data))
    Product.objects.bulk_create(valid_objects)
    return True


def create_base_product_for_xlsx(data):
    from openpyxl import load_workbook
    from .serializers import BasicProductSerializer
    from .models import BasicProduct
    wb_object = load_workbook(f'media/xlsx_products/{data}')
    wb_active = wb_object.active
    max_row = wb_active.max_row
    while True:
        id_ = wb_active.cell(column=2, row=max_row).value
        if id_:
            break
        else:
            max_row -= 1
    valid_objects = []
    for row_ in range(2, max_row + 1):
        new_product = {'name': wb_active.cell(column=2, row=row_).value}
        new_product.update({'name_uz': wb_active.cell(column=2, row=row_).value})
        new_product.update({'name_ru': wb_active.cell(column=3, row=row_).value})
        new_product.update({'category': int(wb_active.cell(column=4, row=row_).value)})
        new_product.update({'description': wb_active.cell(column=5, row=row_).value or '?'})
        new_product.update({'amount_type': wb_active.cell(column=6, row=row_).value})
        new_product.update({'barcode': wb_active.cell(column=7, row=row_).value})
        new_product.update({'is_verified': True})
        serializer = BasicProductSerializer(data=new_product)
        if serializer.is_valid():
            valid_objects.append(BasicProduct(**serializer.validated_data))
    BasicProduct.objects.bulk_create(valid_objects)
    return True


def get_percent_diff(current, previous):
    if previous == 0:
        return 100 if current > 0 else 0
    return round(((current - previous) / previous) * 100, 2)


def get_ranges(time_filter):
    now = timezone.now()

    if time_filter == "day":
        current_start = now.replace(hour=0, minute=0, second=0, microsecond=0)
        current_end = current_start + timedelta(days=1)

        prev_start = current_start - timedelta(days=1)
        prev_end = current_start

    elif time_filter == "week":
        current_start = (now - timedelta(days=now.weekday())).replace(
            hour=0, minute=0, second=0, microsecond=0
        )
        current_end = current_start + timedelta(days=7)

        prev_start = current_start - timedelta(days=7)
        prev_end = current_start

    elif time_filter == "month":
        current_start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        last_day = calendar.monthrange(now.year, now.month)[1]
        current_end = current_start.replace(day=last_day) + timedelta(days=1)

        # previous month
        prev_month = now.month - 1 or 12
        prev_year = now.year if now.month != 1 else now.year - 1
        prev_last_day = calendar.monthrange(prev_year, prev_month)[1]

        prev_start = current_start.replace(year=prev_year, month=prev_month, day=1)
        prev_end = prev_start.replace(day=prev_last_day) + timedelta(days=1)

    elif time_filter == "year":
        current_start = now.replace(month=1, day=1, hour=0, minute=0, second=0, microsecond=0)
        current_end = current_start.replace(year=now.year + 1)

        prev_start = current_start.replace(year=now.year - 1)
        prev_end = current_start

    else:
        return None, None, None, None

    return current_start, current_end, prev_start, prev_end