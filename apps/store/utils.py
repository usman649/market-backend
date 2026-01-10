import numpy as np
import datetime
import random
import string
from math import radians, cos, sin, sqrt, atan2, degrees


def generate_promo_code(length=10):
    prefix = random.choice(string.ascii_uppercase) + random.choice(string.digits)
    characters = string.ascii_uppercase + string.digits
    suffix = ''.join(random.choice(characters) for i in range(length - 2))
    promo_code = prefix + suffix
    return promo_code


def price_with_discount_promocode(promocode, price=0):
    from .models import PromoCode
    promo_code = PromoCode.objects.filter(promocode=promocode, active=True).first()
    if promo_code is None:
        return {'response': f"Invalid {promocode} promo code", 'ok': False}
    elif not promo_code.active or not (promo_code.start_date <= datetime.datetime.now().date() <= promo_code.end_date):
        return {'response': f"Invalid {promocode} promo code", 'ok': False}
    else:
        return {'response': price - price * promo_code.discount / 100, 'ok': True, 'data': promo_code}


def haversine(lat1, lon1, lat2, lon2):
    R = 6371.0  # Yer radiusi (kilometrlar)
    dlat = radians(lat2 - lat1)
    dlon = radians(lon2 - lon1)
    a = sin(dlat / 2) ** 2 + cos(radians(lat1)) * cos(radians(lat2)) * sin(dlon / 2) ** 2
    c = 2 * atan2(sqrt(a), sqrt(1 - a))
    distance = R * c
    return distance


# def bounding_box(latitude, longitude, radius_km):
#     R = 6371.0  # Earth's radius in kilometers
#     lat_change = radius_km / R
#     lon_change = radius_km / (R * cos(radians(latitude)))
#
#     min_lat = latitude - degrees(lat_change)
#     max_lat = latitude + degrees(lat_change)
#     min_lon = longitude - degrees(lon_change)
#     max_lon = longitude + degrees(lon_change)
#
#     return min_lat, max_lat, min_lon, max_lon

# def find_nearby_stores(latitude, longitude, radius_km=2):
#     from .models import Store
#     if latitude is not None and longitude is not None:
#         latitude = float(latitude)
#         longitude = float(longitude)
#         nearby_stores = []
#         for store in Store.objects.all():
#             distance = haversine(latitude, longitude, store.latitude, store.longitude)
#             if distance <= radius_km:
#                 store.distance = distance
#                 nearby_stores.append(store)

#         # Masofaga qarab saralash
#         nearby_stores.sort(key=lambda x: x.distance)

#         # eng yaqin 5 do'konni olish
#         nearby_stores = nearby_stores[:5]
#         return nearby_stores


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


def search_similar_product(pr_name, queryset):
    queryset_array = np.array(list(queryset.lower()))
    fix_min_length = queryset_array.size
    product_name_array = np.array(pr_name.lower().replace('-', " ").split())

    max_possibility = 0

    for word in product_name_array:
        min_length = min(len(word), len(queryset))
        similarity = np.sum(np.array(list(word.lower()))[:min_length] == queryset_array[:min_length])

        possibility = similarity / fix_min_length

        if max_possibility < possibility:
            max_possibility = possibility

    if max_possibility >= 0.65:
        return np.array([pr_name, max_possibility])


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
            # 'store': store.id,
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
