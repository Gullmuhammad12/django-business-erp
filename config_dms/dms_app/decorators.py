from django.core.exceptions import PermissionDenied
from django.contrib.auth.decorators import user_passes_test
from functools import wraps
from django.shortcuts import redirect
from django.contrib import messages

def role_required(allowed_roles=[]):
    """
    Decorator to check if user has required role
    Usage: @role_required(['Admin', 'Accounts User'])
    """
    def decorator(view_func):
        @wraps(view_func)
        def wrapper(request, *args, **kwargs):
            if not request.user.is_authenticated:
                raise PermissionDenied
            
            user_role = request.user.profile.role
            
            if allowed_roles and user_role not in allowed_roles:
                messages.error(request, f'Access denied. {user_role} cannot access this page.')
                raise PermissionDenied
            
            return view_func(request, *args, **kwargs)
        return wrapper
    return decorator

def permission_required(permission):
    """
    Decorator to check if user has specific permission
    Usage: @permission_required('create')
    """
    def decorator(view_func):
        @wraps(view_func)
        def wrapper(request, *args, **kwargs):
            if not request.user.is_authenticated:
                raise PermissionDenied
            
            if not request.user.profile.has_permission(permission):
                messages.error(request, f'You do not have {permission} permission.')
                raise PermissionDenied
            
            return view_func(request, *args, **kwargs)
        return wrapper
    return decorator

def module_access_required(module_name):
    """
    Decorator to check if user can access specific module
    Usage: @module_access_required('clients')
    """
    def decorator(view_func):
        @wraps(view_func)
        def wrapper(request, *args, **kwargs):
            if not request.user.is_authenticated:
                raise PermissionDenied
            
            if not request.user.profile.can_view_module(module_name):
                messages.error(request, f'You do not have access to {module_name} module.')
                raise PermissionDenied
            
            return view_func(request, *args, **kwargs)
        return wrapper
    return decorator

def admin_required(view_func):
    """
    Decorator for admin only access
    Usage: @admin_required
    """
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect('login')
        
        if request.user.profile.role != 'Admin':
            messages.error(request, 'Access denied. Admin privileges required.')
            return redirect('dashboard')
        
        return view_func(request, *args, **kwargs)
    return wrapper

def accounts_user_required(view_func):
    """
    Decorator for accounts user only access
    Usage: @accounts_user_required
    """
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect('login')
        
        if request.user.profile.role not in ['Admin', 'Accounts User']:
            messages.error(request, 'Access denied. Accounts user privileges required.')
            return redirect('dashboard')
        
        return view_func(request, *args, **kwargs)
    return wrapper

def data_entry_required(view_func):
    """
    Decorator for data entry user only access
    Usage: @data_entry_required
    """
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect('login')
        
        if request.user.profile.role not in ['Admin', 'Data Entry User']:
            messages.error(request, 'Access denied. Data entry user privileges required.')
            return redirect('dashboard')
        
        return view_func(request, *args, **kwargs)
    return wrapper

def view_only_required(view_func):
    """
    Decorator for view only access (any authenticated user)
    Usage: @view_only_required
    """
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect('login')
        
        return view_func(request, *args, **kwargs)
    return wrapper

def login_required_message(view_func):
    """
    Decorator that shows message when user is not logged in
    Usage: @login_required_message
    """
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated:
            messages.warning(request, 'Please login to access this page.')
            return redirect('login')
        
        return view_func(request, *args, **kwargs)
    return wrapper