from django.contrib import admin
from django.utils import timezone
from django.urls import reverse
from django.utils.html import format_html
from django.http import HttpResponseRedirect
from django.shortcuts import redirect, render
from django.contrib import messages
from django.template.loader import render_to_string
from django.conf import settings
import os
import io
import tempfile
from django.core.files.base import ContentFile
from django.http import FileResponse
# from weasyprint import HTML, CSS
from .models import TypeDocument, Demande, TypeDiplome, DemandeDiplome, DocumentRequis, DocumentSoumis

@admin.register(TypeDocument)
class TypeDocumentAdmin(admin.ModelAdmin):
    list_display = ['nom', 'description']
    search_fields = ['nom']

@admin.register(TypeDiplome)
class TypeDiplomeAdmin(admin.ModelAdmin):
    list_display = ['type', 'description', 'delai_traitement']
    list_editable = ['delai_traitement']
    search_fields = ['type']

@admin.register(DocumentRequis)
class DocumentRequisAdmin(admin.ModelAdmin):
    list_display = ['type_diplome', 'type_document', 'ordre']
    list_editable = ['ordre']
    list_filter = ['type_diplome']

@admin.register(DocumentSoumis)
class DocumentSoumisAdmin(admin.ModelAdmin):
    list_display = ('demande_diplome', 'document_requis', 'date_soumission', 'verification_status')
    list_filter = ('document_requis', 'date_soumission', 'est_verifie', 'est_authentique')
    search_fields = ('demande_diplome__etudiant__nom', 'document_requis__nom')
    date_hierarchy = 'date_soumission'
    readonly_fields = ('demande_diplome', 'document_requis', 'fichier', 'date_soumission')
    fieldsets = (
        ('Informations du document', {
            'fields': ('demande_diplome', 'document_requis', 'fichier', 'date_soumission')
        }),
        ('Vérification', {
            'fields': ('est_verifie', 'est_authentique', 'commentaire_verification')
        }),
    )
    
    def verification_status(self, obj):
        if not obj.est_verifie:
            return format_html('<span style="color: orange;">En attente</span>')
        elif obj.est_authentique:
            return format_html('<span style="color: green;">Authentique</span>')
        else:
            return format_html('<span style="color: red;">Non authentique</span>')
    verification_status.short_description = 'Statut de vérification'

@admin.register(DemandeDiplome)
class DemandeDiplomeAdmin(admin.ModelAdmin):
    list_display = ('etudiant', 'type_diplome', 'date_demande', 'statut', 'documents_verifies', 'actions_demande')
    list_filter = ('statut', 'type_diplome', 'date_demande')
    search_fields = ('etudiant__user__username', 'etudiant__nom', 'etudiant__prenom')
    date_hierarchy = 'date_demande'
    
    fieldsets = (
        ('Informations de la demande', {
            'fields': ('etudiant', 'type_diplome', 'date_demande')
        }),
        ('Documents soumis', {
            'fields': ('get_documents_soumis',)
        }),
        ('Traitement', {
            'fields': ('statut', 'date_traitement', 'commentaire', 'diplome_pdf')
        }),
    )
    readonly_fields = ('date_demande', 'get_documents_soumis', 'diplome_pdf')

    def documents_verifies(self, obj):
        documents = DocumentSoumis.objects.filter(demande_diplome=obj)
        if not documents:
            return format_html('<span style="color: red;">Aucun document</span>')
        
        total = documents.count()
        verifies = documents.filter(est_verifie=True).count()
        authentiques = documents.filter(est_verifie=True, est_authentique=True).count()
        
        if verifies < total:
            return format_html('<span style="color: orange;">{} sur {}</span>', verifies, total)
        elif authentiques == total:
            return format_html('<span style="color: green;">OK</span>')
        else:
            return format_html('<span style="color: red;">Non conforme</span>')
    documents_verifies.short_description = 'Documents vérifiés'

    def get_documents_soumis(self, obj):
        documents = DocumentSoumis.objects.filter(demande_diplome=obj)
        if not documents:
            return "Aucun document soumis"
        html = "<ul>"
        for doc in documents:
            status = ""
            if doc.est_verifie:
                if doc.est_authentique:
                    status = "<span style='color: green;'>[Authentique]</span>"
                else:
                    status = "<span style='color: red;'>[Non authentique]</span>"
            else:
                status = "<span style='color: orange;'>[Non vérifié]</span>"
                
            verification_url = reverse('admin:demandes_documentsoumis_change', args=[doc.pk])
            html += f"<li>{doc.document_requis.nom}: <a href='{doc.fichier.url}' target='_blank'>Voir le document</a> {status} <a href='{verification_url}'>Vérifier</a></li>"
            if doc.commentaire_verification:
                html += f"<div style='margin-left: 20px; font-style: italic;'>{doc.commentaire_verification}</div>"
        html += "</ul>"
        return format_html(html)
    get_documents_soumis.short_description = "Documents soumis"

    def actions_demande(self, obj):
        buttons = []
        
        # Vérifier si tous les documents sont vérifiés
        documents = DocumentSoumis.objects.filter(demande_diplome=obj)
        tous_verifies = documents.count() > 0 and documents.count() == documents.filter(est_verifie=True).count()
        tous_authentiques = documents.count() > 0 and documents.count() == documents.filter(est_verifie=True, est_authentique=True).count()
        
        if obj.statut == 'en_attente' and tous_verifies:
            if tous_authentiques:
                accept_url = reverse('admin_accept_demande_diplome', args=[obj.pk])
                buttons.append(f'<a class="button" style="background-color: #4CAF50; color: white;" href="{accept_url}">Accepter</a>')
            
            reject_url = reverse('admin_reject_demande_diplome', args=[obj.pk])
            buttons.append(f'<a class="button" style="background-color: #f44336; color: white;" href="{reject_url}">Rejeter</a>')
        
        elif obj.statut == 'en_traitement':
            generate_url = reverse('admin_generate_diplome', args=[obj.pk])
            buttons.append(f'<a class="button" style="background-color: #2196F3; color: white;" href="{generate_url}">Générer le diplôme</a>')
        
        elif obj.statut == 'terminee' and obj.diplome_pdf:
            view_url = obj.diplome_pdf.url
            buttons.append(f'<a class="button" href="{view_url}" target="_blank">Voir le diplôme</a>')
        
        if not buttons:
            return '-'
        
        return format_html('&nbsp;'.join(buttons))
    actions_demande.short_description = 'Actions'

    def get_urls(self):
        from django.urls import path
        urls = super().get_urls()
        custom_urls = [
            path(
                'accept/<int:demande_id>/',
                self.admin_site.admin_view(self.accept_demande),
                name='admin_accept_demande_diplome',
            ),
            path(
                'reject/<int:demande_id>/',
                self.admin_site.admin_view(self.reject_demande),
                name='admin_reject_demande_diplome',
            ),
            path(
                'generate/<int:demande_id>/',
                self.admin_site.admin_view(self.generate_diplome),
                name='admin_generate_diplome',
            ),
        ]
        return custom_urls + urls
    
    def accept_demande(self, request, demande_id):
        demande = DemandeDiplome.objects.get(pk=demande_id)
        
        # Vérifier que tous les documents sont authentiques
        documents = DocumentSoumis.objects.filter(demande_diplome=demande)
        if not documents.exists():
            messages.error(request, "Aucun document n'a été soumis pour cette demande.")
            return HttpResponseRedirect(reverse('admin:demandes_demandediplome_change', args=[demande_id]))
            
        if documents.filter(est_verifie=False).exists():
            messages.error(request, "Tous les documents n'ont pas été vérifiés.")
            return HttpResponseRedirect(reverse('admin:demandes_demandediplome_change', args=[demande_id]))
            
        if documents.filter(est_verifie=True, est_authentique=False).exists():
            messages.error(request, "Des documents non authentiques ont été détectés.")
            return HttpResponseRedirect(reverse('admin:demandes_demandediplome_change', args=[demande_id]))
        
        # Accepter la demande
        demande.statut = 'en_traitement'
        demande.save()
        
        messages.success(request, f"La demande de diplôme de {demande.etudiant} a été acceptée.")
        return HttpResponseRedirect(reverse('admin:demandes_demandediplome_changelist'))
    
    def reject_demande(self, request, demande_id):
        demande = DemandeDiplome.objects.get(pk=demande_id)
        
        # Vérifier les documents pour motif de rejet
        documents = DocumentSoumis.objects.filter(demande_diplome=demande)
        raison_rejet = ""
        
        if not documents.exists():
            raison_rejet = "Aucun document soumis"
        elif documents.filter(est_verifie=False).exists():
            raison_rejet = "Documents non vérifiés"
        elif documents.filter(est_verifie=True, est_authentique=False).exists():
            non_auth = documents.filter(est_verifie=True, est_authentique=False)
            docs_non_auth = ", ".join([doc.document_requis.nom for doc in non_auth])
            raison_rejet = f"Documents non authentiques: {docs_non_auth}"
        
        # Rejeter la demande
        demande.statut = 'rejetee'
        demande.date_traitement = timezone.now()
        if raison_rejet:
            demande.commentaire = raison_rejet if not demande.commentaire else f"{demande.commentaire}\n{raison_rejet}"
        demande.save()
        
        messages.warning(request, f"La demande de diplôme de {demande.etudiant} a été rejetée.")
        return HttpResponseRedirect(reverse('admin:demandes_demandediplome_changelist'))
    
    def generate_diplome(self, request, demande_id):
        demande = DemandeDiplome.objects.get(pk=demande_id)
        
        # Vérifier que la demande est en traitement
        if demande.statut != 'en_traitement':
            messages.error(request, "La demande doit être en traitement pour générer un diplôme.")
            return HttpResponseRedirect(reverse('admin:demandes_demandediplome_change', args=[demande_id]))
            
        # Informations pour le diplôme
        context = {
            'demande': demande,
            'etudiant': demande.etudiant,
            'type_diplome': demande.type_diplome.get_type_display(),
            'date': timezone.now().strftime('%d/%m/%Y'),
        }
        
        # Générer le HTML
        html_string = render_to_string('demandes/diplome_template.html', context)
        
        # Utiliser WeasyPrint pour convertir HTML en PDF
        html = HTML(string=html_string, base_url=request.build_absolute_uri('/'))
        pdf_file = io.BytesIO()
        css = CSS(string='''
        @page {
            size: A4 landscape;
            margin: 1cm;
        }
        body {
            font-family: serif;
            text-align: center;
        }
        .diplome {
            border: 2px solid #000;
            padding: 2cm;
            margin: 0 auto;
            width: 80%;
            height: 80%;
        }
        h1 {
            font-size: 28px;
            margin-bottom: 1cm;
        }
        .university-name {
            font-size: 24px;
            margin-bottom: 1cm;
        }
        .student-name {
            font-size: 22px;
            margin: 1cm 0;
        }
        .diploma-type {
            font-size: 26px;
            margin: 1cm 0;
            font-weight: bold;
        }
        .date {
            margin-top: 2cm;
        }
        .signature {
            margin-top: 1cm;
        }
        ''')
        html.write_pdf(pdf_file, stylesheets=[css])
        pdf_file.seek(0)
        
        # Sauvegarder le fichier PDF
        pdf_filename = f"diplome_{demande.type_diplome.type}_{demande.etudiant.nom}_{demande.etudiant.prenom}.pdf"
        demande.diplome_pdf.save(pdf_filename, ContentFile(pdf_file.read()))
        
        # Mettre à jour le statut de la demande
        demande.statut = 'terminee'
        demande.date_traitement = timezone.now()
        demande.save()
        
        messages.success(request, f"Le diplôme a été généré avec succès.")
        return HttpResponseRedirect(reverse('admin:demandes_demandediplome_change', args=[demande_id]))

@admin.register(Demande)
class DemandeAdmin(admin.ModelAdmin):
    list_display = ('etudiant', 'type_document', 'date_demande', 'statut', 'actions_buttons')
    list_filter = ('statut', 'type_document')
    search_fields = ('etudiant__username', 'etudiant__email')
    date_hierarchy = 'date_demande'
    readonly_fields = ('etudiant', 'type_document', 'date_demande', 'commentaire')
    fieldsets = (
        ('Informations de la demande', {
            'fields': ('etudiant', 'type_document', 'date_demande')
        }),
        ('Commentaire de l\'étudiant', {
            'fields': ('commentaire',)
        }),
        ('Traitement de la demande', {
            'fields': ('statut', 'date_traitement', 'document_pdf')
        }),
    )
    
    def actions_buttons(self, obj):
        if obj.statut == 'en_attente':
            accept_url = reverse('admin:accept_demande', args=[obj.pk])
            reject_url = reverse('admin:reject_demande', args=[obj.pk])
            return format_html(
                '<a class="button" href="{}">Accepter</a>&nbsp;'
                '<a class="button" href="{}">Rejeter</a>',
                accept_url, reject_url
            )
        elif obj.statut == 'en_traitement':
            complete_url = reverse('admin:complete_demande', args=[obj.pk])
            return format_html(
                '<a class="button" href="{}">Terminer</a>',
                complete_url
            )
        return '-'
    
    actions_buttons.short_description = 'Actions'
    
    def accept_demande(self, request, demande_id):
        demande = Demande.objects.get(pk=demande_id)
        demande.statut = 'en_traitement'
        demande.save()
        self.message_user(request, f'La demande de {demande.etudiant.username} a été mise en traitement.')
        return redirect('admin:demandes_demande_changelist')
    
    def reject_demande(self, request, demande_id):
        demande = Demande.objects.get(pk=demande_id)
        demande.statut = 'rejetee'
        demande.date_traitement = timezone.now()
        demande.save()
        self.message_user(request, f'La demande de {demande.etudiant.username} a été rejetée.')
        return redirect('admin:demandes_demande_changelist')
    
    def complete_demande(self, request, demande_id):
        demande = Demande.objects.get(pk=demande_id)
        demande.statut = 'terminee'
        demande.date_traitement = timezone.now()
        demande.save()
        self.message_user(request, f'La demande de {demande.etudiant.username} a été terminée.')
        return redirect('admin:demandes_demande_changelist')
    
    def get_urls(self):
        from django.urls import path
        urls = super().get_urls()
        custom_urls = [
            path(
                'accept/<int:demande_id>/',
                self.admin_site.admin_view(self.accept_demande),
                name='accept_demande',
            ),
            path(
                'reject/<int:demande_id>/',
                self.admin_site.admin_view(self.reject_demande),
                name='reject_demande',
            ),
            path(
                'complete/<int:demande_id>/',
                self.admin_site.admin_view(self.complete_demande),
                name='complete_demande',
            ),
        ]
        return custom_urls + urls
