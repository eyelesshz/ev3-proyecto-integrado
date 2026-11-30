from functools import wraps

from django.contrib.auth.decorators import login_required
from django.http import HttpResponseForbidden


def tiene_rol(user, *roles):
    return user.is_authenticated and (user.is_superuser or user.groups.filter(name__in=roles).exists())


def requiere_rol(*roles):
    def decorador(view):
        @wraps(view)
        @login_required
        def wrapper(request, *args, **kwargs):
            if not tiene_rol(request.user, *roles):
                return HttpResponseForbidden('No tienes permisos para esta acción.')
            return view(request, *args, **kwargs)

        return wrapper

    return decorador
