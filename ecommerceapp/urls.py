from django.urls import path
from ecommerceapp import views

urlpatterns = [
    path('', views.index, name="index"),
    path('search/', views.search, name="search"),
    path('contact', views.contact, name="contact"),
    path('about', views.about, name="about"),
    path('profile', views.profile, name="profile"),
    path('checkout/', views.checkout, name="Checkout"),
    # Admin Dashboard Routes
    path('admin-dashboard/', views.admin_dashboard, name='admin_dashboard'),
    path('admin-add-product/', views.admin_add_product, name='admin_add_product'),
    path('update-product/<int:product_id>/', views.update_product, name='update_product'),
    path('delete-product/<int:product_id>/', views.delete_product, name='delete_product'),
    path('update-order-status/<str:order_id>/', views.update_order_status, name='update_order_status'),
    path('get-order-details/<str:order_id>/', views.get_order_details, name='get_order_details'),
    # Removed PayTm integration route
]
