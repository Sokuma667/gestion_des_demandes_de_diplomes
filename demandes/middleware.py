from django.shortcuts import redirect
from django.urls import reverse
from django.contrib import messages

class AuthenticationMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        # Liste des URLs protégées qui nécessitent une authentification
        protected_urls = [
            '/etudiant/',
            '/etudiant/demande/nouvelle/',
            '/dashboard/',
        ]
        
        # Vérifier si l'URL actuelle est protégée et si l'utilisateur n'est pas connecté
        if any(request.path.startswith(url) for url in protected_urls) and not request.user.is_authenticated:
            # Ajouter un message d'avertissement
            messages.warning(request, "Vous devez être connecté pour accéder à cette page.")
            
            # Rediriger vers la page de connexion appropriée
            if request.path.startswith('/etudiant/'):
                return redirect(reverse('login_etudiant'))
            elif request.path.startswith('/dashboard/'):
                return redirect(reverse('login_admin'))
            else:
                return redirect(reverse('login_choice'))
        
        response = self.get_response(request)
        return response
