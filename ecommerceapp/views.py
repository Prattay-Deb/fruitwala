from django.shortcuts import render,redirect
from ecommerceapp.models import Contact,Product,OrderUpdate,Orders
from django.contrib import messages
from math import ceil
from ecommerceapp import keys
from django.conf import settings
import json

# Create your views here.
from django.contrib.admin.views.decorators import staff_member_required
from django.http import JsonResponse
from django.core.files.storage import default_storage
from django.views.decorators.http import require_POST
import json

@staff_member_required
def admin_dashboard(request):
    products = Product.objects.all().order_by('-id')
    orders = Orders.objects.all().order_by('-order_id')  # Changed from timestamp to order_id
    context = {
        'products': products,
        'orders': orders
    }
    return render(request, 'admin_dashboard.html', context)

@staff_member_required
@require_POST
def admin_add_product(request):
    try:
        product = Product(
            product_name=request.POST['product_name'],
            category=request.POST['category'],
            price=request.POST['price'],
            unit=request.POST['unit'],
            desc=request.POST['desc']
        )
        
        if 'image' in request.FILES:
            image = request.FILES['image']
            image_path = f'images/{image.name}'
            default_storage.save(image_path, image)
            product.image = image_path
            
        product.save()
        messages.success(request, 'Product added successfully!')
        
    except Exception as e:
        messages.error(request, f'Error adding product: {str(e)}')
    
    return redirect('admin_dashboard')

@staff_member_required
@require_POST
def update_product(request, product_id):
    try:
        # Get the product or return 404
        product = Product.objects.get(id=product_id)
        
        # Validate required fields
        required_fields = ['product_name', 'category', 'price', 'unit']
        for field in required_fields:
            if not request.POST.get(field):
                return JsonResponse({
                    'status': 'error',
                    'message': f'{field.replace("_", " ").title()} is required'
                }, status=400)
        
        # Validate price is numeric and positive
        try:
            price = float(request.POST['price'])
            if price <= 0:
                return JsonResponse({
                    'status': 'error',
                    'message': 'Price must be greater than 0'
                }, status=400)
        except ValueError:
            return JsonResponse({
                'status': 'error',
                'message': 'Price must be a valid number'
            }, status=400)
        
        # Update product fields
        product.product_name = request.POST['product_name']
        product.category = request.POST['category']
        product.price = price
        product.unit = request.POST['unit']
        
        # Save changes
        product.save()
        
        return JsonResponse({
            'status': 'success',
            'message': 'Product updated successfully'
        })
    except Product.DoesNotExist:
        return JsonResponse({
            'status': 'error',
            'message': 'Product not found'
        }, status=404)
    except Exception as e:
        return JsonResponse({
            'status': 'error',
            'message': f'Error updating product: {str(e)}'
        }, status=500)

@staff_member_required
@require_POST
def delete_product(request, product_id):
    try:
        # Get the product or return 404
        product = Product.objects.get(id=product_id)
        
        # Store product name for the response
        product_name = product.product_name
        
        # Delete the product image if it exists
        if product.image:
            try:
                default_storage.delete(product.image.path)
            except Exception as e:
                # Log the error but continue with product deletion
                print(f"Error deleting image for product {product_id}: {str(e)}")
        
        # Delete the product
        product.delete()
        
        return JsonResponse({
            'status': 'success',
            'message': f'Product "{product_name}" has been deleted successfully'
        })
    except Product.DoesNotExist:
        return JsonResponse({
            'status': 'error',
            'message': 'Product not found'
        }, status=404)
    except Exception as e:
        return JsonResponse({
            'status': 'error',
            'message': f'Error deleting product: {str(e)}'
        }, status=500)

@staff_member_required
@require_POST
def update_order_status(request, order_id):
    try:
        order = Orders.objects.get(order_id=order_id)
        status = request.POST.get('status')
        if status in ['Pending', 'Shipped', 'Delivered']:
            order.status = status
            order.save()
            
            # Create order update
            update = OrderUpdate(
                order_id=order_id,
                update_desc=f"Order {status}",
                status=status
            )
            update.save()
            
            return JsonResponse({'status': 'success'})
    except Orders.DoesNotExist:
        return JsonResponse({'status': 'error', 'message': 'Order not found'}, status=404)
    except Exception as e:
        return JsonResponse({'status': 'error', 'message': str(e)}, status=500)

@staff_member_required
def get_order_details(request, order_id):
    try:
        order = Orders.objects.get(order_id=order_id)
        updates = OrderUpdate.objects.filter(order_id=order_id)
        items = json.loads(order.items_json)
        
        context = {
            'order': order,
            'updates': updates,
            'items': items
        }
        return render(request, 'order_details.html', context)
    except Orders.DoesNotExist:
        return JsonResponse({'status': 'error', 'message': 'Order not found'}, status=404)

def search(request):
    query = request.GET.get('query', '')
    if query:
        # Search in product name, category, and description
        products = Product.objects.filter(
            product_name__icontains=query) | Product.objects.filter(
            category__icontains=query) | Product.objects.filter(
            desc__icontains=query)
        
        # Format products for template
        allProds = []
        if products:
            # Group products by category
            categories = {}
            for product in products:
                if product.category not in categories:
                    categories[product.category] = []
                categories[product.category].append(product)
            
            # Create slides for each category
            for category, prods in categories.items():
                n = len(prods)
                nSlides = n // 4 + ceil((n / 4) - (n // 4))
                allProds.append([prods, range(1, nSlides), nSlides])
    else:
        allProds = []
    
    # Return only necessary data for template
    # Cart is handled by JavaScript/localStorage
    params = {
        'allProds': allProds,
        'query': query,
        'title': f'Search results for: {query}' if query else 'Search'
    }
    return render(request, "index.html", params)

def index(request):

    allProds = []
    catprods = Product.objects.values('category','id')
    cats = {item['category'] for item in catprods}
    # Desired order
    ordered_cats = ["Seasonal Favorites", "Exotic Picks", "Tropical Fruits"]
    # Add desired categories first if present
    for cat in ordered_cats:
        if cat in cats:
            prod = Product.objects.filter(category=cat)
            n = len(prod)
            nSlides = n // 4 + ceil((n / 4) - (n // 4))
            allProds.append([prod, range(1, nSlides), nSlides])
    # Add any other categories (not in ordered_cats) at the end
    for cat in cats:
        if cat not in ordered_cats:
            prod = Product.objects.filter(category=cat)
            n = len(prod)
            nSlides = n // 4 + ceil((n / 4) - (n // 4))
            allProds.append([prod, range(1, nSlides), nSlides])

    params = {'allProds': allProds}
    return render(request, "index.html", params)

    
def contact(request):
    if request.method=="POST":
        name=request.POST.get("name")
        email=request.POST.get("email")
        desc=request.POST.get("desc")
        pnumber=request.POST.get("pnumber")
        myquery=Contact(name=name,email=email,desc=desc,phonenumber=pnumber)
        myquery.save()
        messages.info(request,"we will get back to you soon..")
        return render(request,"contact.html")


    return render(request,"contact.html")

def about(request):
    return render(request,"about.html")



def checkout(request):
    from django.contrib import messages
    if not request.user.is_authenticated:
        messages.warning(request,"Login & Try Again")
        return redirect('/auth/login')

    if request.method=="POST":
        items_json = request.POST.get('itemsJson', '')
        name = request.POST.get('name', '')
        amount = request.POST.get('amt')
        email = request.POST.get('email', '')
        address1 = request.POST.get('address1', '')
        address2 = request.POST.get('address2','')
        city = request.POST.get('city', '')
        state = request.POST.get('state', '')
        zip_code = request.POST.get('zip_code', '')
        phone = request.POST.get('phone', '')
        # Prevent order placement if cart is empty
        import json
        try:
            cart_data = json.loads(items_json)
        except Exception:
            cart_data = {}
        if not cart_data or all(qty == 0 for qty, *_ in cart_data.values()):
            from django.contrib import messages
            messages.error(request, "Your cart is empty! Please add items before placing an order.")
            return render(request, 'checkout.html')
        Order = Orders(items_json=items_json,name=name,amount=amount, email=email, address1=address1,address2=address2,city=city,state=state,zip_code=zip_code,phone=phone)
        print(amount)
        Order.save()
        update = OrderUpdate(order_id=Order.order_id,update_desc="the order has been placed")
        update.save()
        # Automatically mark payment as PAID for test app
        Order.paymentstatus = "PAID"
        Order.save()
        response_dict = {
            'ORDERID': Order.order_id,
            'TXNAMOUNT': amount,
            'RESPCODE': '01',
            'RESPMSG': 'Payment successful (test mode)',
            'paymentstatus': 'PAID'
        }
        return render(request, 'paymentstatus.html', {'response': response_dict})

    return render(request, 'checkout.html')





def profile(request):
    if not request.user.is_authenticated:
        messages.warning(request,"Login & Try Again")
        return redirect('/auth/login')
    
    currentuser = request.user
    
    # Handle profile update form submission
    if request.method == "POST":
        from authcart.models import UserProfile
        
        # Get or create user profile
        profile, created = UserProfile.objects.get_or_create(user=currentuser)
        
        # Update user fields
        new_username = request.POST.get('username', '').strip()
        
        # Check if username is changed and available
        if new_username and new_username != currentuser.username:
            from django.contrib.auth.models import User
            if User.objects.filter(username=new_username).exclude(id=currentuser.id).exists():
                messages.error(request, "This username is already taken. Please choose another one.")
                return redirect('/profile')
            currentuser.username = new_username
            
        currentuser.first_name = request.POST.get('first_name', '')
        currentuser.last_name = request.POST.get('last_name', '')
        currentuser.email = request.POST.get('email', '')
        currentuser.save()
        
        # Update profile fields
        profile.phone = request.POST.get('phone', '')
        
        # Handle date of birth with validation
        dob = request.POST.get('date_of_birth')
        if dob:
            from datetime import datetime
            try:
                # Parse and validate the date
                dob_date = datetime.strptime(dob, '%Y-%m-%d').date()
                if dob_date > datetime.now().date():
                    messages.error(request, "Date of birth cannot be in the future")
                    return redirect('/profile')
                profile.date_of_birth = dob_date
            except ValueError:
                messages.error(request, "Invalid date format for date of birth")
                return redirect('/profile')
        else:
            profile.date_of_birth = None
            
        profile.address = request.POST.get('address', '')
        profile.bio = request.POST.get('bio', '')
        
        # Handle profile picture upload
        if 'profile_picture' in request.FILES:
            profile.profile_picture = request.FILES['profile_picture']
        
        profile.save()
        messages.success(request, "Profile updated successfully!")
        return redirect('/profile')
    
    # Get order history
    import json
    items = Orders.objects.filter(email=currentuser.email)
    rid = ""
    status = []
    items_with_products = []
    for i in items:
        myid = i.oid
        if myid:
            rid = myid.replace("ShopyCart","")
        # Parse items_json for display
        try:
            products_raw = json.loads(i.items_json)
        except Exception:
            products_raw = {}
        # Format products for display
        products = []
        for key, value in products_raw.items():
            # value can be [qty, name, price] or dict
            if isinstance(value, list) and len(value) == 3:
                # Get product unit from database
                try:
                    product = Product.objects.get(product_name=value[1])
                    unit = product.unit
                except Product.DoesNotExist:
                    unit = 'kg'  # default unit
                # Clean the price value to remove any existing unit text
                price = value[2]
                if isinstance(price, str):
                    price = price.replace('Tk/kg', '').replace('Tk/piece', '').replace('Tk/dozen', '').replace('Tk/gm', '').strip()
                products.append({
                    'code': key,
                    'quantity': value[0],
                    'name': value[1],
                    'price': price,
                    'unit': unit
                })
            elif isinstance(value, dict):
                products.append({
                    'code': key,
                    'quantity': value.get('quantity', ''),
                    'name': value.get('name', key),
                    'price': value.get('price', '')
                })
            else:
                products.append({
                    'code': key,
                    'quantity': value,
                    'name': key,
                    'price': ''
                })
        items_with_products.append({
            'order': i,
            'products': products
        })
    try:
        if rid and rid.isdigit():
            status = OrderUpdate.objects.filter(order_id=int(rid))
        else:
            status = []
    except ValueError:
        status = []
    context = {"items_with_products": items_with_products, "status": status}
    return render(request, "profile.html", context)