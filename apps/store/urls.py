from django.urls import path
from rest_framework import routers
from .views import ProductViewSet, CheckPromoCodeView, OrderViewSet, CategoryViewSet, AddProduct, ProductCreateViewSet, \
    ProductUpdateViewSet, ProductDeleteViewSet, BasicProductCreateViewSet, BasicProductUpdateViewSet, \
    BasicProductDeleteViewSet, DashboardViewSet, DashboardCategoryDetailViewSet
from .views import ProductViewSet, CheckPromoCodeView, OrderViewSet, CategoryViewSet, AddProduct, PromoCodeViewSet

router = routers.DefaultRouter()

urlpatterns = [
    path('category/', CategoryViewSet.as_view({'get': 'get_all_categories', "post": "post"})),
    path("category/<int:pk>/", CategoryViewSet.as_view({'patch': 'patch', 'delete': 'delete'})),
    path('category/<int:pk>/detailed_statistics/', CategoryViewSet.as_view({'get': 'get_category_count'}),name='get_category_count'),
    path('category/<int:pk>/statistics/date/',CategoryViewSet.as_view({'get': 'get_statistics_date'}),name='category-statistics-date'),
    path('category/statistics/by_category/',CategoryViewSet.as_view({'get': 'get_statistics_by_category'}),name='statistics-by-category'),
    path('store/products/', ProductViewSet.as_view({'get': 'list'}), name='product-list'),
    path('store/products/discount/', ProductViewSet.as_view({'get': 'get_discount_product'})),
    path('store/products/popular/', ProductViewSet.as_view({'get': 'get_popular_products'})),
    path('store/products/popular/list/', ProductViewSet.as_view({'get': 'get_popular_products_list'}),name='popular-list'),

    path('store/products/<int:pk>/', ProductViewSet.as_view({'get': 'retrieve'})),
    path('store/products/same_products/<int:pk>/', ProductViewSet.as_view({'get': 'get_same_product'})),
    path('store/products/feature/', ProductViewSet.as_view({'post': 'featured_add_or_update'}), name='featured-add'),
    path('store/products/feature-list/', ProductViewSet.as_view({'get': 'get_featured_products'}),
         name='featured-list'),
    path('store/products/check/', ProductViewSet.as_view({'post': 'check_products_availability'})),
    path('store/products/most-viewed/', ProductViewSet.as_view({'get': 'most_viewed_products'})),
    path('store/products/most-viewed/list/', ProductViewSet.as_view({'get': 'most_viewed_products_list'})),

    path('store/products/filter/', ProductViewSet.as_view({'post': 'filter_'}), name='product-filter-list'),
    path('store/products/chace_name/', ProductViewSet.as_view({'get': "filter_products_name"})),
    path('store/check_promo_code/', CheckPromoCodeView.as_view({'post': 'check_promo_code'})),
    path('store/comment/', ProductViewSet.as_view({'post': 'create_comment'}), name='create_comment'),
    path('store/comments/<int:pk>/', ProductViewSet.as_view({'get': 'get_comments'})),

    path('store/order/', OrderViewSet.as_view({'post': 'create'}), name='order-create'),
    path('store/order/<int:pk>/', OrderViewSet.as_view({"delete": "delete", "patch": "update"}), name='order-update'),
    path('store/order/canceled/<int:pk>/', OrderViewSet.as_view({'get': 'canceled'}), name='order-canceled'),
    path('store/orders/', OrderViewSet.as_view({'get': 'get_order_list'}), name='order-list'),

    path('store/orders/<int:pk>/', OrderViewSet.as_view({'get': 'get_order_object'}), name='order-object'),
    path('store/order/detail/<int:pk>/', OrderViewSet.as_view({'get': 'get_order_item'}), name='get-order-item'),

    path('store/orders/last/', OrderViewSet.as_view({'get': 'get_last_order'}), name='order-last'),
    path('store/order/info/', OrderViewSet.as_view({'get': 'sales_info'}), name='order-info'),

    path('store/dashboard/cards/', OrderViewSet.as_view({'get': 'cards'}), name='card-info'),
    path('store/order/total/count/', OrderViewSet.as_view({'get': 'dashboard_order_count'}), name='total orders'),
    # monthly orders' count with filter
    path('store/order/total/price/', OrderViewSet.as_view({'get': 'dashboard_order_total_price'}),
         name='total order price'),
    path('store/create/product_xlsx/', AddProduct.as_view({'post': 'add_product'}),
         name='add-product'),
    path('store/promocode/create/', PromoCodeViewSet.as_view({'post': 'post'}),
         name='promocode-create'),
    path('store/promocode/delete/<int:pk>/', PromoCodeViewSet.as_view({'delete': 'delete'}),
         name='promocode-delete'),
    path('store/promocode/update/<int:pk>/', PromoCodeViewSet.as_view({'patch': 'patch'}),
         name='promocode-update'),
    path('store/promocode/', PromoCodeViewSet.as_view({'get': 'get'}),
         name='promocode-get'),
    path('store/promocode/<int:pk>/',PromoCodeViewSet.as_view({'get': 'get_promo_code'}),
         name='promocode-get-detail'),
    path('store/promocode/<int:pk>/usage/', PromoCodeViewSet.as_view({'get': 'get_promo_code_usage'}),
         name='get-promocode-usage'),
    path('store/promocode/<int:pk>/rules/', PromoCodeViewSet.as_view({'get': 'get_promo_code_rules'}),
         name='get-promocode-rules'),
    path('store/promocode/usage-statistic/',PromoCodeViewSet.as_view({'get': 'get_promo_code_usage_statistic'}),
         name='get-promocode-usage-statistic'),
    path('store/promocode/<int:pk>/usage-statistic/', PromoCodeViewSet.as_view({'get': 'get_promo_code_usage_statistic_detail'}),
         name='get-promocode-usage-statistic-detail'),


    path("store/products/create/", ProductCreateViewSet.as_view({"post": "create_product"}), name="create-product"),
    path("store/products/update/<int:pk>/", ProductUpdateViewSet.as_view({"patch": "update_product"}),
         name="update-product"),
    path("store/products/delete/<int:pk>/", ProductDeleteViewSet.as_view({"delete": "delete_product"}),
         name="delete-product"),

    path("store/basic-products/create/", BasicProductCreateViewSet.as_view({"post": "create_basic_product"}),
         name="create-basic-product"),
    path("store/basic-products/update/<int:pk>/", BasicProductUpdateViewSet.as_view({"patch": "update_basic_product"}),
         name="update-basic-product"),
    path("store/basic-products/delete/<int:pk>/", BasicProductDeleteViewSet.as_view({"delete": "delete_basic_product"}),
         name="delete-basic-product"),
    path('store/user/order/<int:pk>/',OrderViewSet.as_view({'get': 'get_user_order'}),
         name='user-order'),
    path('store/user/order/statistic/<int:pk>/', OrderViewSet.as_view({'get': 'get_user_order_statistic'}),
         name='user-order-statistic'
         ),
    path("dashboard/store/orders", OrderViewSet.as_view({"get": "get_all_orders"}), name="order-list"),
    path("dashboard/store/users/order", OrderViewSet.as_view({"get": "get_user_last_order"}), name="user-last-order-list"),
    path("dashboard/store/orders/sales/", DashboardViewSet.as_view({"get": "dashboard_category_sales"}), name="dashboard-category-sales"),
    path("dashboard/store/category/detail/", DashboardCategoryDetailViewSet.as_view({"get": "dashboard_category_detail"}), name="dashboard-category-detail"),
]

urlpatterns += router.urls
