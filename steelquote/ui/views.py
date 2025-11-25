from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import datetime, timedelta
from decimal import Decimal
from typing import Any

from django import forms
from django.db import models
from django.contrib import messages
from django.http import HttpRequest, HttpResponse, JsonResponse
from django.shortcuts import redirect, get_object_or_404
from django.template.response import TemplateResponse
from django.urls import reverse
from django.utils import timezone
from django.utils.html import format_html
from django.utils.translation import gettext as _
from django.views.decorators.http import require_GET, require_http_methods

from steelquote.rfq.models import Project as ProjectModel, RFQ, RFQFile
from steelquote.clients.models import Client


@dataclass
class Project:
    pk: int
    name: str
    code: str
    client: str
    sector: str
    status: str
    updated_at: datetime

    def get_status_display(self) -> str:
        mapping = {
            "estimating": _("Estimating"),
            "quoted": _("Quoted"),
            "won": _("Won"),
            "lost": _("Lost"),
        }
        return mapping.get(self.status, self.status.title())

    def get_sector_display(self) -> str:
        mapping = {
            "warehouse": _("Warehouse"),
            "mezzanine": _("Mezzanine"),
            "facade": _("Facade"),
            "truss": _("Truss"),
            "misc": _("Miscellaneous"),
        }
        return mapping.get(self.sector, self.sector.title())

    @property
    def status_badge(self) -> str:
        return {
            "won": "success",
            "quoted": "info",
            "lost": "warning",
        }.get(self.status, "info")


@dataclass
class Quote:
    pk: int
    reference: str
    project: str
    client: str
    status: str
    total: Decimal
    valid_until: datetime
    can_generate: bool = True
    edit_url: str = "#"
    remind_url: str = "#"
    estimate_url: str = "#"
    prepared_by: str = ""

    def get_status_display(self) -> str:
        mapping = {
            "draft": _("Draft"),
            "sent": _("Sent"),
            "approved": _("Approved"),
            "declined": _("Declined"),
        }
        return mapping.get(self.status, self.status.title())

    @property
    def status_badge(self) -> str:
        return {
            "approved": "success",
            "declined": "warning",
            "sent": "info",
        }.get(self.status, "info")


SAMPLE_PROJECTS = [
    Project(
        pk=1,
        name="Dubai Logistics Hub",
        code="PRJ-500",
        client="Emirates Logistics",
        sector="warehouse",
        status="estimating",
        updated_at=timezone.now() - timedelta(days=3),
    ),
    Project(
        pk=2,
        name="Marina Skywalk",
        code="PRJ-502",
        client="Skyline Developments",
        sector="facade",
        status="quoted",
        updated_at=timezone.now() - timedelta(days=1),
    ),
    Project(
        pk=3,
        name="Expo Assembly Plant",
        code="PRJ-503",
        client="Future Industries",
        sector="truss",
        status="won",
        updated_at=timezone.now() - timedelta(days=5),
    ),
]

SAMPLE_QUOTES = [
    Quote(
        pk=1,
        reference="Q-2024-045",
        project="Dubai Logistics Hub",
        client="Emirates Logistics",
        status="draft",
        total=Decimal("5675000.00"),
        valid_until=timezone.now() + timedelta(days=18),
    ),
    Quote(
        pk=2,
        reference="Q-2024-052",
        project="Marina Skywalk",
        client="Skyline Developments",
        status="sent",
        total=Decimal("3124000.00"),
        valid_until=timezone.now() + timedelta(days=10),
    ),
    Quote(
        pk=3,
        reference="Q-2024-060",
        project="Expo Assembly Plant",
        client="Future Industries",
        status="approved",
        total=Decimal("7125000.00"),
        valid_until=timezone.now() + timedelta(days=25),
    ),
]

ACTIVITY_LOG = [
    {"message": _("Quote Q-2024-052 sent to Skyline Developments"), "timestamp": _("5 minutes ago")},
    {"message": _("Estimate updated for Dubai Logistics Hub"), "timestamp": _("1 hour ago")},
    {"message": _("New RFQ received from Gulf Constructions"), "timestamp": _("3 hours ago")},
]

BOQ_ITEMS = [
    ["ST-101", _("Portal frames"), "120 t", "S275", "Galvanized"],
    ["ST-245", _("Purlins"), "45 t", "S275", _("Factory prime")],
    ["ST-310", _("Bracing"), "15 t", "S355", _("Intumescent")],
]


class ProjectForm(forms.ModelForm):
    client_name = forms.CharField(
        label=_("Client"),
        required=True,
        help_text=_("Enter client name (will be created if doesn't exist)")
    )
    notes = forms.CharField(
        required=False, 
        widget=forms.Textarea(attrs={'rows': 3}),
        label=_("Notes")
    )
    team_members = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={'rows': 4, 'placeholder': 'One team member per line. Format: Name|Role|Initials'}),
        label=_("Team Members"),
        help_text=_("Format: Name|Role|Initials (one per line). Example: Amira Hassan|Estimator|AH")
    )
    
    class Meta:
        model = ProjectModel
        fields = ['name', 'code', 'sector', 'site_location', 'currency']
        
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Make code optional and auto-generate if not provided
        self.fields['code'].required = False
        self.fields['code'].help_text = _("Auto-generated if left empty")
        
        if self.instance and self.instance.pk:
            self.fields['client_name'].initial = self.instance.client.name
            # Load team members if stored
            team_data = getattr(self.instance, 'team_members_json', None)
            if team_data and isinstance(team_data, list):
                team_lines = []
                for member in team_data:
                    name = member.get('name', '')
                    role = member.get('role', '')
                    initials = member.get('initials', '')
                    team_lines.append(f"{name}|{role}|{initials}")
                self.fields['team_members'].initial = '\n'.join(team_lines)
            elif hasattr(self.instance, 'team_members'):
                # Fallback: if there's a text field
                self.fields['team_members'].initial = self.instance.team_members
    
    def clean_code(self):
        """Auto-generate code if not provided."""
        import re
        from datetime import datetime
        
        code = self.cleaned_data.get('code', '').strip()
        if not code:
            # Generate code from project name
            project_name = self.cleaned_data.get('name', '')
            name_part = re.sub(r'[^A-Za-z0-9]+', '', project_name)[:10].upper()
            if not name_part:
                name_part = 'PRJ'
            
            # Add microsecond for better uniqueness
            timestamp = datetime.now().strftime('%y%m%d%H%M%S')
            code = f"{name_part}-{timestamp}"
        
        # Validate and ensure uniqueness
        # Get existing instance pk if editing
        current_pk = getattr(self.instance, 'pk', None)
        
        # Check if code already exists (excluding current instance if editing)
        existing_project = ProjectModel.objects.filter(code=code)
        if current_pk:
            existing_project = existing_project.exclude(pk=current_pk)
        
        if existing_project.exists():
            # If code exists, append a random suffix
            import random
            code = f"{code}-{random.randint(1000, 9999)}"
        
        return code
    
    def save(self, commit=True):
        # Get or create client
        client_name = self.cleaned_data.get('client_name', '').strip()
        if client_name:
            # Generate a code from name if creating new client
            import re
            client_code = re.sub(r'[^A-Za-z0-9]+', '', client_name)[:20].upper()
            if not client_code:
                client_code = 'CLI'
            
            client, created = Client.objects.get_or_create(
                name=client_name,
                defaults={
                    'code': f"{client_code}-{Client.objects.count() + 1}",
                    'sector': 'contractor',  # Default sector
                }
            )
            self.instance.client = client
        
        # Parse and save team members
        team_members_text = self.cleaned_data.get('team_members', '').strip()
        if team_members_text:
            team_members = []
            for line in team_members_text.split('\n'):
                line = line.strip()
                if line:
                    parts = [p.strip() for p in line.split('|')]
                    if len(parts) >= 2:
                        team_members.append({
                            'name': parts[0],
                            'role': parts[1] if len(parts) > 1 else '',
                            'initials': parts[2] if len(parts) > 2 else parts[0][:2].upper()
                        })
            # Store in a JSON field if available, otherwise skip for now
            if hasattr(self.instance, 'team_members_json'):
                self.instance.team_members_json = team_members
        
        if commit:
            self.instance.save()
        return self.instance


def dashboard(request: HttpRequest) -> TemplateResponse:
    context = {
        "kpis": [
            {"label": _("Pipeline value"), "value": "AED 18.6M", "delta": "+4.2%", "caption": _("vs last 30 days")},
            {"label": _("Avg. margin"), "value": "12.4%", "delta": "+0.8%", "caption": _("target 15%")},
            {"label": _("Win rate"), "value": "42%", "delta": "+3%", "caption": _("converted this quarter")},
            {"label": _("Estimates out"), "value": "8", "delta": "+2", "caption": _("awaiting review")},
        ],
        "activity": ACTIVITY_LOG,
        "risks": [
            {"name": _("Material price volatility"), "likelihood": "Medium", "impact": "High", "description": _("Monitor steel index for Q2 adjustments.")},
            {"name": _("Site access (night work)"), "likelihood": "High", "impact": "Medium", "description": _("Coordinate logistic plan with municipality.")},
        ],
        "breadcrumbs_items": [{"label": _("Dashboard")}],
        "projects_url": reverse("ui:projects-list"),
        "quotes_url": reverse("ui:quotes-list"),
    }
    return TemplateResponse(request, "dashboard/index.html", context)


@require_GET
def activity_feed(request: HttpRequest) -> TemplateResponse:
    return TemplateResponse(
        request,
        "dashboard/_activity.html",
        {"activity": ACTIVITY_LOG},
    )


def _project_rows(projects: list[Project]) -> list[list[str]]:
    rows: list[list[str]] = []
    for project in projects:
        rows.append(
            [
                format_html(
                    '<div class="flex flex-col"><span class="font-medium text-slate-900 dark:text-slate-100">{name}</span><span class="text-xs text-slate-500 dark:text-slate-400">{code}</span></div>',
                    name=project.name,
                    code=project.code,
                ),
                project.client,
                project.get_sector_display(),
                format_html(
                    '<span class="badge badge-{variant}">{label}</span>',
                    variant=project.status_badge,
                    label=project.get_status_display(),
                ),
                project.updated_at.strftime("%b %d, %Y"),
                format_html(
                    '<a class="btn btn-ghost btn-sm" href="{url}">{text}</a>',
                    url=reverse("ui:projects-detail", args=[project.pk]),
                    text=_("Open"),
                ),
            ]
        )
    return rows


@require_GET
def projects_list(request: HttpRequest) -> TemplateResponse:
    context = {
        "breadcrumbs_items": [{"label": _("Projects")}],
        "sectors": ProjectForm().fields["sector"].choices,
        "statuses": [
            ("estimating", _("Estimating")),
            ("quoted", _("Quoted")),
            ("won", _("Won")),
            ("lost", _("Lost")),
        ],
        "project_form": ProjectForm(),
        "form_action": reverse("ui:projects-create"),
    }
    return TemplateResponse(request, "projects/list.html", context)


@require_GET
def projects_table(request: HttpRequest) -> TemplateResponse:
    query = request.GET.get("q", "").lower()
    
    # Fetch real projects from database
    projects_qs = ProjectModel.objects.select_related('client').all()
    
    # Filter by search query
    if query:
        projects_qs = projects_qs.filter(
            models.Q(name__icontains=query) | 
            models.Q(client__name__icontains=query) |
            models.Q(code__icontains=query)
        )
    
    # Convert to list for counting
    projects_list = list(projects_qs)
    total_projects = ProjectModel.objects.count()
    
    headers = [
        {"label": _("Project"), "sort": True, "sort_url": request.path + "?sort=name"},
        {"label": _("Client")},
        {"label": _("Sector")},
        {"label": _("Status")},
        {"label": _("Updated")},
        {"label": _("Actions")},
    ]
    
    # Convert database objects to rows (HTML strings for table cells)
    rows = []
    for project in projects_list:
        rows.append(
            [
                format_html('<strong>{}</strong><br><small class="text-slate-500 dark:text-slate-400">{}</small>', project.name, project.code),
                project.client.name,
                project.get_sector_display(),
                format_html('<span class="badge badge-info">{}</span>', project.get_status_display()),
                project.updated_at.strftime("%b %d, %Y"),
                format_html('<a href="{}" class="text-indigo-600 hover:text-indigo-700 dark:text-indigo-400 dark:hover:text-indigo-300 text-sm font-medium">{}</a>', 
                           reverse("ui:project-detail", kwargs={"pk": project.pk}), _("Open")),
            ]
        )
    
    context = {
        "headers": headers,
        "rows": rows,
        "pagination": {
            "summary": _("Showing {count} of {total} projects").format(count=len(projects_list), total=total_projects),
            "prev": None,
            "next": None,
        },
        "empty_title_text": _("No projects yet"),
        "empty_description_text": _("Create your first project to start estimating."),
    }
    template = "projects/_table.html"
    return TemplateResponse(request, template, context)


@require_http_methods(["GET", "POST"])
def projects_create(request: HttpRequest) -> HttpResponse:
    form = ProjectForm(request.POST or None)
    if request.method == "POST":
        if form.is_valid():
            try:
                # Save the project
                project = form.save(commit=False)
                # Set the created_by field if user is authenticated
                if hasattr(request, 'user') and request.user.is_authenticated:
                    project.created_by = request.user
                    project.updated_by = request.user
                project.save()
                
                # Return success for AJAX request
                if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                    return JsonResponse({
                        'success': True,
                        'message': _("Project created successfully!"),
                        'project_id': project.pk
                    })
                
                # For non-AJAX, redirect to project list
                return redirect('ui:projects-list')
            except Exception as e:
                # Log the error
                print(f"Error saving project: {e}")
                if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                    return JsonResponse({
                        'success': False,
                        'message': str(e),
                        'errors': form.errors
                    }, status=400)
        else:
            # Return form errors for AJAX
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return JsonResponse({
                    'success': False,
                    'message': _("Please correct the errors below."),
                    'errors': form.errors
                }, status=400)
    
    return TemplateResponse(
        request,
        "projects/form.html",
        {"form": form, "action": reverse("ui:projects-create")},
    )


@require_http_methods(["GET", "POST"])
def projects_edit(request: HttpRequest, pk: int) -> HttpResponse:
    project = get_object_or_404(ProjectModel.objects.select_related('client'), pk=pk)
    form = ProjectForm(request.POST or None, instance=project)
    
    if request.method == "POST":
        if form.is_valid():
            try:
                # Save the project
                project = form.save(commit=False)
                # Set the updated_by field if user is authenticated
                if hasattr(request, 'user') and request.user.is_authenticated:
                    project.updated_by = request.user
                project.save()
                
                # Return success for AJAX request
                if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                    return JsonResponse({
                        'success': True,
                        'message': _("Project updated successfully!"),
                        'project_id': project.pk
                    })
                
                # For non-AJAX, redirect to project detail
                return redirect('ui:project-detail', pk=project.pk)
            except Exception as e:
                # Log the error
                print(f"Error updating project: {e}")
                if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                    return JsonResponse({
                        'success': False,
                        'message': str(e),
                        'errors': form.errors
                    }, status=400)
        else:
            # Return form errors for AJAX
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return JsonResponse({
                    'success': False,
                    'message': _("Please correct the errors below."),
                    'errors': form.errors
                }, status=400)
    
    breadcrumbs_items = [
        {"label": _("Projects"), "url": reverse("ui:projects-list")},
        {"label": project.name, "url": reverse("ui:project-detail", args=[project.pk])},
        {"label": _("Edit")},
    ]
    
    return TemplateResponse(
        request,
        "projects/edit.html",
        {
            "form": form,
            "project": project,
            "action": reverse("ui:projects-edit", args=[project.pk]),
            "breadcrumbs_items": breadcrumbs_items,
        },
    )


@require_GET
def project_detail(request: HttpRequest, pk: int) -> TemplateResponse:
    # Fetch real project from database
    project = get_object_or_404(ProjectModel.objects.select_related('client'), pk=pk)
    
    # Load team members from project
    team = []
    team_data = getattr(project, 'team_members_json', None)
    if team_data and isinstance(team_data, list):
        team = team_data
    elif hasattr(project, 'team_members') and project.team_members:
        # Parse from text field
        for line in project.team_members.split('\n'):
            line = line.strip()
            if line:
                parts = [p.strip() for p in line.split('|')]
                if len(parts) >= 2:
                    team.append({
                        'name': parts[0],
                        'role': parts[1] if len(parts) > 1 else '',
                        'initials': parts[2] if len(parts) > 2 else parts[0][:2].upper(),
                        'avatar': ''
                    })
    else:
        # Default team if none stored
        team = [
            {"name": _("Amira Hassan"), "role": _("Estimator"), "avatar": "", "initials": "AH"},
            {"name": _("Jamal Faris"), "role": _("Project Manager"), "avatar": "", "initials": "JF"},
            {"name": _("Sara Al Mansoori"), "role": _("Sales"), "avatar": "", "initials": "SM"},
        ]
    context = {
        "project": project,
        "breadcrumbs_items": [
            {"label": _("Projects"), "url": reverse("ui:projects-list")},
            {"label": project.name},
        ],
        "projects_url": reverse("ui:projects-list"),
        "quotes_url": reverse("ui:quotes-list"),
        "generate_quote_url": reverse("ui:project-generate-quote", args=[project.pk]),
        "edit_url": reverse("ui:projects-edit", args=[project.pk]),
        "team": team,
    }
    return TemplateResponse(request, "projects/detail.html", context)


@require_http_methods(["GET", "POST"])
def project_generate_quote(request: HttpRequest, pk: int) -> HttpResponse:
    """Generate/create a quote from the project's latest estimate."""
    from steelquote.estimation.models import Estimate
    from steelquote.quotations.models import Quote
    from decimal import Decimal
    
    project = get_object_or_404(ProjectModel, pk=pk)
    
    # Get the latest estimate for this project
    estimate = Estimate.objects.filter(project=project).order_by('-created_at').first()
    
    if not estimate:
        messages.error(request, _("No estimate found for this project. Please generate an estimate first."))
        return redirect('ui:project-detail', pk=pk)
    
    # Create or get quote from estimate
    quote, created = Quote.objects.get_or_create(
        estimate=estimate,
        defaults={
            'language': Quote.Language.EN,
            'margin_pct': estimate.margin_pct or Decimal('10.0'),
            'validity_days': 30,
            'status': Quote.Status.DRAFT,
            'prepared_by': request.user if request.user.is_authenticated else None,
        }
    )
    
    # Redirect to quote detail page
    return redirect('ui:quotes-detail', pk=quote.pk)


@require_GET
def project_boq(request: HttpRequest, pk: int) -> TemplateResponse:
    headers = [
        {"label": _("Item")},
        {"label": _("Description")},
        {"label": _("Quantity")},
        {"label": _("Grade")},
        {"label": _("Finish")},
    ]
    rows = [
        [
            item[0],
            format_html('<span class="text-sm text-slate-700 dark:text-slate-200">{}</span>', item[1]),
            item[2],
            item[3],
            item[4],
        ]
        for item in BOQ_ITEMS
    ]
    context = {
        "headers": headers,
        "rows": rows,
        "empty_title_text": _("No BOQ items"),
        "empty_description_text": _("Upload drawings or add BOQ lines to populate this table."),
    }
    return TemplateResponse(request, "projects/_boq_table.html", context)


def _quote_rows(quotes: list[Quote]) -> list[list[str]]:
    rows: list[list[str]] = []
    for quote in quotes:
        rows.append(
            [
                format_html(
                    '<div class="flex flex-col"><span class="font-medium text-slate-900 dark:text-slate-100">{ref}</span><span class="text-xs text-slate-500 dark:text-slate-400">{project}</span></div>',
                    ref=quote.reference,
                    project=quote.project,
                ),
                quote.client,
                format_html('<span class="badge badge-{variant}">{label}</span>', variant=quote.status_badge, label=quote.get_status_display()),
                f"{quote.total:,.2f} AED",
                quote.valid_until.strftime("%b %d, %Y"),
                format_html('<a class="btn btn-ghost btn-sm" href="{url}">{text}</a>', url=reverse("ui:quotes-detail", args=[quote.pk]), text=_("View")),
            ]
        )
    return rows


@require_GET
def quotes_list(request: HttpRequest) -> TemplateResponse:
    from django.urls import reverse
    context = {
        "breadcrumbs_items": [{"label": _("Quotes")}],
        "statuses": [
            ("draft", _("Draft")),
            ("sent", _("Sent")),
            ("approved", _("Approved")),
            ("declined", _("Declined")),
        ],
        "create_url": reverse("ui:projects-list"),
    }
    return TemplateResponse(request, "quotes/list.html", context)


@require_GET
def quotes_table(request: HttpRequest) -> TemplateResponse:
    rows = _quote_rows(SAMPLE_QUOTES)
    context = {
        "headers": [
            {"label": _("Quote"), "sort": True, "sort_url": request.path + "?sort=reference"},
            {"label": _("Client")},
            {"label": _("Status")},
            {"label": _("Total")},
            {"label": _("Valid until")},
            {"label": _("Actions")},
        ],
        "rows": rows,
        "pagination": {
            "summary": _("Showing {count} of {total} quotes").format(count=len(rows), total=len(SAMPLE_QUOTES)),
            "prev": None,
            "next": None,
        },
        "empty_title_text": _("No quotes found"),
        "empty_description_text": _("Draft a quote from an existing estimate to see it here."),
    }
    return TemplateResponse(request, "quotes/_table.html", context)


@require_GET
def quote_detail(request: HttpRequest, pk: int) -> TemplateResponse:
    from steelquote.quotations.models import Quote as QuoteModel, QuoteRevision
    from datetime import timedelta
    
    try:
        quote_obj = QuoteModel.objects.select_related('estimate', 'estimate__project', 'estimate__project__client', 'prepared_by').get(pk=pk)
        
        # Get latest revision with PDF if available
        latest_revision = quote_obj.revisions.filter(pdf_file__isnull=False).first()
        pdf_url = None
        pdf_download_url = None
        if latest_revision and latest_revision.pdf_file:
            # Use revision download endpoint for proper download support
            pdf_url = latest_revision.pdf_file.url  # For viewing
            pdf_download_url = reverse("ui:quote-revision-pdf-download", args=[quote_obj.pk, latest_revision.pk])
        
        # Convert to dataclass for template compatibility
        quote = Quote(
            pk=quote_obj.pk,
            reference=f"Q{quote_obj.estimate.project.code}-{quote_obj.pk}",
            project=str(quote_obj.estimate.project),
            client=str(quote_obj.estimate.project.client),
            status=quote_obj.status,
            total=quote_obj.estimate.grand_total,
            valid_until=timezone.now().date() + timedelta(days=quote_obj.validity_days),
            can_generate=quote_obj.status == QuoteModel.Status.DRAFT,
            edit_url=reverse("ui:quotes-edit", args=[quote_obj.pk]),
            estimate_url=reverse("ui:project-detail", args=[quote_obj.estimate.project.pk]),
            prepared_by=str(quote_obj.prepared_by) if quote_obj.prepared_by else "",
        )
    except QuoteModel.DoesNotExist:
        # Fallback to sample data
        quote = next((q for q in SAMPLE_QUOTES if q.pk == pk), SAMPLE_QUOTES[0])
        pdf_url = None
        latest_revision = None
    
    context = {
        "quote": quote,
        "quote_obj": quote_obj if 'quote_obj' in locals() else None,
        "pdf_url": pdf_url,
        "pdf_download_url": pdf_download_url if 'pdf_download_url' in locals() else None,
        "latest_revision": latest_revision,
        "breadcrumbs_items": [
            {"label": _("Quotes"), "url": reverse("ui:quotes-list")},
            {"label": quote.reference},
        ],
        "quotes_url": reverse("ui:quotes-list"),
    }
    return TemplateResponse(request, "quotes/detail.html", context)


@require_http_methods(["POST"])
def quote_generate_pdf(request: HttpRequest, pk: int) -> HttpResponse:
    """Generate PDF for a quote (UI endpoint)."""
    from steelquote.quotations.models import Quote as QuoteModel
    from steelquote.quotations.pdf_generator import generate_quotation_pdf
    import json
    
    quote = get_object_or_404(QuoteModel.objects.select_related('estimate', 'estimate__project'), pk=pk)
    
    try:
        data = json.loads(request.body) if request.body else {}
        language = data.get('language', 'en')
        
        # Generate PDF using the quote's estimate
        file_path, is_pdf, error_message = generate_quotation_pdf(quote.estimate.project, quote.estimate, language)
        
        # Return download URL - use a view URL instead of direct media URL
        from django.urls import reverse
        file_url = reverse("ui:quote-pdf-download", args=[quote.pk]) + f"?file={file_path.name}"
        
        if is_pdf:
            return JsonResponse({
                "success": True,
                "message": _("PDF generated successfully!"),
                "pdf_filename": file_path.name,
                "pdf_url": file_url,
                "pdf_path": str(file_path),
                "is_pdf": True
            })
        else:
            # PDF generation failed, fallback text file was generated
            return JsonResponse({
                "success": False,
                "error": error_message or _("PDF generation failed. A text file was generated instead."),
                "pdf_filename": file_path.name,
                "pdf_url": file_url,
                "pdf_path": str(file_path),
                "is_pdf": False,
                "fallback_file": True
            }, status=500)
        
    except Exception as e:
        import logging
        import traceback
        logger = logging.getLogger(__name__)
        logger.error(f"PDF generation failed: {e}")
        logger.error(traceback.format_exc())
        
        return JsonResponse({
            "success": False,
            "error": str(e)
        }, status=500)


@require_http_methods(["GET", "POST"])
def quotes_edit(request: HttpRequest, pk: int) -> HttpResponse:
    """Edit a quote."""
    from steelquote.quotations.models import Quote as QuoteModel
    
    quote = get_object_or_404(QuoteModel.objects.select_related('estimate', 'estimate__project'), pk=pk)
    
    if request.method == "POST":
        try:
            data = json.loads(request.body) if request.body else request.POST
            
            # Update quote fields
            if 'validity_days' in data:
                quote.validity_days = int(data['validity_days'])
            if 'status' in data:
                quote.status = data['status']
            if 'margin_pct' in data:
                from decimal import Decimal
                quote.margin_pct = Decimal(str(data['margin_pct']))
            
            quote.save()
            
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return JsonResponse({
                    'success': True,
                    'message': _("Quote updated successfully!"),
                    'quote_id': quote.pk
                })
            
            return redirect('ui:quotes-detail', pk=quote.pk)
            
        except Exception as e:
            import logging
            logger = logging.getLogger(__name__)
            logger.error(f"Error updating quote: {e}")
            
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return JsonResponse({
                    'success': False,
                    'message': str(e)
                }, status=400)
    
    # For now, just redirect back - can add edit form later
    messages.info(request, _("Quote editing form coming soon. For now, quotes are managed through the estimate."))
    return redirect('ui:quotes-detail', pk=quote.pk)


@require_GET
def quote_items(request: HttpRequest, pk: int) -> TemplateResponse:
    headers = [
        {"label": _("Category")},
        {"label": _("Description")},
        {"label": _("Quantity")},
        {"label": _("Unit cost")},
        {"label": _("Total")},
    ]
    rows = [
        ["Material", _("Primary steel package"), "500 t", "3,800 AED", "1,900,000 AED"],
        ["Surface", _("Blast & prime"), "15,000 m²", "22 AED", "330,000 AED"],
        ["Erection", _("Dubai site team"), "1 lot", "—", "750,000 AED"],
    ]
    context = {
        "headers": headers,
        "rows": rows,
        "empty_title_text": _("No line items"),
        "empty_description_text": _("Add estimation items to generate a detailed quote."),
    }
    return TemplateResponse(request, "quotes/_items.html", context)


def login(request: HttpRequest) -> HttpResponse:
    from django.contrib import auth
    
    if request.method == "POST":
        username = request.POST.get("username", "")
        password = request.POST.get("password", "")
        user = auth.authenticate(request, username=username, password=password)
        
        if user is not None:
            auth.login(request, user)
            return redirect("ui:dashboard")
        else:
            context = {
                "register_url": reverse("ui:register"),
                "error": _("Invalid username or password"),
                "username": username,
            }
            return TemplateResponse(request, "auth/login.html", context)
    
    context = {"register_url": reverse("ui:register")}
    return TemplateResponse(request, "auth/login.html", context)


def password_reset(request: HttpRequest) -> TemplateResponse:
    return TemplateResponse(request, "auth/password_reset.html", {})


def register(request: HttpRequest) -> HttpResponse:
    from django.contrib import auth
    from django.contrib.auth import get_user_model
    
    User = get_user_model()
    
    if request.method == "POST":
        username = request.POST.get("username", "")
        email = request.POST.get("email", "")
        password = request.POST.get("password", "")
        password2 = request.POST.get("password2", "")
        first_name = request.POST.get("first_name", "")
        last_name = request.POST.get("last_name", "")
        
        errors = []
        
        if not username or not email or not password:
            errors.append(_("Please fill in all required fields"))
        elif password != password2:
            errors.append(_("Passwords do not match"))
        elif len(password) < 8:
            errors.append(_("Password must be at least 8 characters"))
        elif User.objects.filter(username=username).exists():
            errors.append(_("Username already exists"))
        elif User.objects.filter(email=email).exists():
            errors.append(_("Email already exists"))
        
        if not errors:
            user = User.objects.create_user(
                username=username,
                email=email,
                password=password,
                first_name=first_name,
                last_name=last_name,
            )
            auth.login(request, user)
            return redirect("ui:dashboard")
        
        context = {
            "login_url": reverse("ui:login"),
            "errors": errors,
            "username": username,
            "email": email,
            "first_name": first_name,
            "last_name": last_name,
        }
        return TemplateResponse(request, "auth/register.html", context)
    
    context = {"login_url": reverse("ui:login")}
    return TemplateResponse(request, "auth/register.html", context)


def profile_settings(request: HttpRequest) -> TemplateResponse:
    if request.user.is_authenticated:
        first_name = request.user.first_name or "Alex"
        last_name = request.user.last_name or "Dawoud"
        email = request.user.email or "alex@example.com"
        initials = f"{first_name[0]}{last_name[0]}" if first_name and last_name else "AD"
    else:
        first_name = "Alex"
        last_name = "Dawoud"
        email = "alex@example.com"
        initials = "AD"
    
    context = {
        "breadcrumbs_items": [
            {"label": _("Settings")},
            {"label": _("Profile")},
        ],
        "profile": {
            "avatar_url": "",
            "initials": initials,
            "first_name": first_name,
            "last_name": last_name,
            "email": email,
            "phone": "+971 50 000 0000",
        }
    }
    return TemplateResponse(request, "settings/profile.html", context)


def profile_password(request: HttpRequest) -> HttpResponse:
    return redirect("ui:profile-settings")


# RFQ Views
@require_http_methods(["GET", "POST"])
def rfq_upload(request: HttpRequest, project_pk: int) -> HttpResponse:
    """Handle RFQ file upload for a project."""
    project = get_object_or_404(ProjectModel, pk=project_pk)
    
    if request.method == "POST":
        try:
            # Handle file uploads
            files = request.FILES.getlist('files')
            if not files:
                return JsonResponse({
                    'success': False,
                    'message': _('No files uploaded')
                }, status=400)
            
            # Get or create RFQ for this project
            rfq = RFQ.objects.filter(project=project).first()
            if not rfq:
                rfq = RFQ.objects.create(
                    project=project,
                    received_at=timezone.now().date(),
                    source=request.POST.get('source', 'upload'),
                    notes=request.POST.get('notes', ''),
                    created_by=request.user if request.user.is_authenticated else None,
                    updated_by=request.user if request.user.is_authenticated else None,
                )
            
            uploaded_files = []
            for uploaded_file in files:
                # Determine file type from extension
                file_ext = uploaded_file.name.split('.')[-1].lower()
                file_type = 'pdf' if file_ext == 'pdf' else file_ext
                
                # Validate file type
                if file_type not in ['pdf', 'dwg', 'ifc', 'xlsx']:
                    file_type = 'pdf'  # Default to pdf
                
                # Create RFQ file record
                rfq_file = RFQFile.objects.create(
                    rfq=rfq,
                    file=uploaded_file,
                    file_type=file_type,
                    created_by=request.user if request.user.is_authenticated else None,
                    updated_by=request.user if request.user.is_authenticated else None,
                )
                uploaded_files.append({
                    'id': rfq_file.pk,
                    'name': uploaded_file.name,
                    'type': file_type
                })
            
            # Automatically trigger AI parsing after upload
            try:
                import logging
                logger = logging.getLogger(__name__)
                from steelquote.ai_parser.tasks import parse_rfq_files
                # Start parsing asynchronously (don't wait for completion)
                try:
                    parse_rfq_files.delay(project.id)
                    logger.info(f"Triggered AI parsing for project {project.id} after file upload")
                except Exception as celery_error:
                    # If Celery not available, run synchronously in background
                    logger.warning(f"Celery not available, parsing will run synchronously: {celery_error}")
                    import threading
                    def run_parse():
                        try:
                            from steelquote.ai_parser.tasks import _parse_rfq_files_internal
                            _parse_rfq_files_internal(project.id)
                        except Exception as e:
                            logger.error(f"Background parsing failed: {e}")
                    threading.Thread(target=run_parse, daemon=True).start()
            except Exception as parse_error:
                import logging
                logger = logging.getLogger(__name__)
                logger.warning(f"Failed to trigger parsing: {parse_error}")
                # Continue - upload was successful even if parsing fails
            
            return JsonResponse({
                'success': True,
                'message': str(_('Files uploaded successfully! AI parsing started automatically.')),
                'rfq_id': rfq.pk,
                'files': uploaded_files
            })
            
        except Exception as e:
            import traceback
            traceback.print_exc()  # Log full error
            return JsonResponse({
                'success': False,
                'message': str(e)
            }, status=500)
    
    return TemplateResponse(request, "projects/_rfq_upload.html", {
        'project': project
    })


@require_GET
def rfq_list(request: HttpRequest, project_pk: int) -> HttpResponse:
    """List RFQs for a project."""
    project = get_object_or_404(ProjectModel, pk=project_pk)
    rfqs = RFQ.objects.filter(project=project).prefetch_related('files')
    
    return TemplateResponse(request, "projects/_rfq_list.html", {
        'project': project,
        'rfqs': rfqs
    })


@require_GET
def project_estimation(request: HttpRequest, project_pk: int) -> HttpResponse:
    """Display AI estimation results for a project."""
    from steelquote.estimation.models import Estimate
    
    project = get_object_or_404(ProjectModel, pk=project_pk)
    estimate = Estimate.objects.filter(project=project).order_by('-created_at').first()
    has_rfq_files = project.rfqs.filter(files__isnull=False).exists()
    
    return TemplateResponse(request, "projects/_estimation.html", {
        'project': project,
        'estimate': estimate,
        'has_rfq_files': has_rfq_files,
    })


@require_http_methods(["POST"])
def estimate_send_email(request: HttpRequest, estimate_id: int) -> HttpResponse:
    """Send quotation email for an estimate (UI endpoint - no API auth required)."""
    from steelquote.estimation.models import Estimate
    from steelquote.quotations.pdf_generator import generate_quotation_pdf
    from steelquote.quotations.email_sender import send_quotation_email
    import json
    
    estimate = get_object_or_404(Estimate.objects.select_related('project'), pk=estimate_id)
    
    try:
        data = json.loads(request.body) if request.body else {}
        recipients = data.get('recipients', [])
        
        if not recipients:
            return JsonResponse({
                "success": False,
                "error": _("No recipients provided")
            }, status=400)
        
        # Generate PDF first
        file_path, is_pdf, error_message = generate_quotation_pdf(estimate.project, estimate)
        
        if not is_pdf:
            return JsonResponse({
                "success": False,
                "error": error_message or _("PDF generation failed. Cannot send email without PDF.")
            }, status=500)
        
        # Send email
        success = send_quotation_email(
            project=estimate.project,
            estimate=estimate,
            pdf_path=file_path,
            recipients=recipients,
            cc=data.get('cc', []),
            message=data.get('message', '')
        )
        
        if success:
            return JsonResponse({
                "success": True,
                "message": _("Email sent successfully to {recipients}").format(recipients=", ".join(recipients))
            })
        else:
            return JsonResponse({
                "success": False,
                "error": _("Email delivery failed")
            }, status=500)
            
    except Exception as e:
        import logging
        import traceback
        logger = logging.getLogger(__name__)
        logger.error(f"Email sending failed: {e}")
        logger.error(traceback.format_exc())
        
        return JsonResponse({
            "success": False,
            "error": str(e)
        }, status=500)


@require_http_methods(["POST"])
def estimate_generate_pdf(request: HttpRequest, estimate_id: int) -> HttpResponse:
    """Generate PDF for an estimate (UI endpoint - no API auth required)."""
    from steelquote.estimation.models import Estimate
    from steelquote.quotations.pdf_generator import generate_quotation_pdf
    import json
    
    estimate = get_object_or_404(Estimate.objects.select_related('project'), pk=estimate_id)
    
    try:
        data = json.loads(request.body) if request.body else {}
        language = data.get('language', 'en')
        
        # Generate PDF
        file_path, is_pdf, error_message = generate_quotation_pdf(estimate.project, estimate, language)
        
        # Return download URL
        from django.conf import settings
        from django.urls import reverse
        media_url = settings.MEDIA_URL.rstrip('/')
        file_url = f"{media_url}/quotations/{file_path.name}"
        
        if is_pdf:
            return JsonResponse({
                "success": True,
                "message": _("PDF generated successfully!"),
                "pdf_filename": file_path.name,
                "pdf_url": file_url,
                "pdf_path": str(file_path),
                "is_pdf": True
            })
        else:
            # PDF generation failed, fallback text file was generated
            return JsonResponse({
                "success": False,
                "error": error_message or _("PDF generation failed. A text file was generated instead."),
                "pdf_filename": file_path.name,
                "pdf_url": file_url,
                "pdf_path": str(file_path),
                "is_pdf": False,
                "fallback_file": True
            }, status=500)
        
    except Exception as e:
        import logging
        import traceback
        logger = logging.getLogger(__name__)
        logger.error(f"PDF generation failed: {e}")
        logger.error(traceback.format_exc())
        
        return JsonResponse({
            "success": False,
            "error": str(e)
        }, status=500)


@require_GET
def quote_revision_pdf_download(request: HttpRequest, quote_pk: int, revision_id: int) -> HttpResponse:
    """Download/serve a PDF file from a quote revision."""
    from steelquote.quotations.models import Quote as QuoteModel, QuoteRevision
    from django.http import FileResponse, Http404
    import os
    
    quote = get_object_or_404(QuoteModel, pk=quote_pk)
    revision = get_object_or_404(QuoteRevision, pk=revision_id, quote=quote)
    
    if not revision.pdf_file:
        raise Http404("PDF file not found")
    
    # Check if user wants to download (force download) or view inline
    download = request.GET.get('download', 'false').lower() == 'true'
    
    # Open file
    file_handle = revision.pdf_file.open('rb')
    
    # Create response
    response = FileResponse(file_handle, content_type='application/pdf')
    
    # Set appropriate Content-Disposition header
    filename = revision.pdf_file.name.split('/')[-1]  # Get just the filename
    if download:
        response['Content-Disposition'] = f'attachment; filename="{filename}"'
    else:
        response['Content-Disposition'] = f'inline; filename="{filename}"'
    
    # Add cache control headers
    response['Cache-Control'] = 'private, max-age=3600'
    response['X-Content-Type-Options'] = 'nosniff'
    
    # Set content length
    try:
        file_size = revision.pdf_file.size
    except AttributeError:
        # Fallback: seek to end and get position
        current_pos = revision.pdf_file.tell()
        revision.pdf_file.seek(0, os.SEEK_END)
        file_size = revision.pdf_file.tell()
        revision.pdf_file.seek(current_pos)
    response['Content-Length'] = str(file_size)
    
    return response


@require_GET
def quote_pdf_download(request: HttpRequest, pk: int) -> HttpResponse:
    """Download/serve a PDF file for a quote."""
    from steelquote.quotations.models import Quote as QuoteModel
    from django.conf import settings
    from django.http import FileResponse, Http404
    from pathlib import Path
    import os
    
    quote = get_object_or_404(QuoteModel.objects.select_related('estimate'), pk=pk)
    
    # Get filename from query parameter
    filename = request.GET.get('file')
    if not filename:
        raise Http404("File not specified")
    
    # Construct full path
    file_path = Path(settings.MEDIA_ROOT) / "quotations" / filename
    
    # Security check: ensure file exists and is in the quotations directory
    if not file_path.exists() or not file_path.is_file():
        raise Http404("File not found")
    
    # Ensure the file is actually in the quotations directory (path traversal protection)
    try:
        file_path.resolve().relative_to(Path(settings.MEDIA_ROOT) / "quotations")
    except ValueError:
        raise Http404("Invalid file path")
    
    # Determine content type based on file extension
    if filename.endswith('.pdf'):
        content_type = 'application/pdf'
    elif filename.endswith('.txt'):
        content_type = 'text/plain'
    else:
        content_type = 'application/octet-stream'
    
    # Check if user wants to download (force download) or view inline
    download = request.GET.get('download', 'false').lower() == 'true'
    
    # Open file in binary mode
    file_handle = open(file_path, 'rb')
    
    # Create response
    response = FileResponse(file_handle, content_type=content_type)
    
    # Set appropriate Content-Disposition header
    if download:
        # Force download
        response['Content-Disposition'] = f'attachment; filename="{filename}"'
    else:
        # Open in browser (inline)
        response['Content-Disposition'] = f'inline; filename="{filename}"'
    
    # Add cache control headers for better browser compatibility
    response['Cache-Control'] = 'private, max-age=3600'
    response['X-Content-Type-Options'] = 'nosniff'
    
    # Set content length
    file_size = os.path.getsize(file_path)
    response['Content-Length'] = str(file_size)
    
    return response


@require_http_methods(["POST"])
def rfq_parse(request: HttpRequest, project_pk: int) -> HttpResponse:
    """Trigger AI parsing for RFQ files in a project (UI endpoint - no API auth required)."""
    from steelquote.rfq.models import RFQ
    from steelquote.ai_parser.tasks import parse_rfq_files
    
    project = get_object_or_404(ProjectModel, pk=project_pk)
    
    # Find RFQ for this project
    rfq = RFQ.objects.filter(project=project).first()
    
    if not rfq:
        return JsonResponse({
            "success": False,
            "message": _("No RFQ found for this project")
        }, status=400)
    
    if not rfq.files.exists():
        return JsonResponse({
            "success": False,
            "message": _("No files uploaded yet")
        }, status=400)
    
    try:
        # Try async with Celery
        task = parse_rfq_files.delay(project.id)
        
        return JsonResponse({
            "success": True,
            "message": _("AI parsing started! Results will appear shortly."),
            "task_id": task.id,
            "rfq_id": rfq.pk
        })
    except Exception as e:
        # Fallback: run synchronously if Celery not available
        import logging
        logger = logging.getLogger(__name__)
        logger.warning(f"Celery not available, running parse synchronously: {e}")
        
        try:
            from steelquote.ai_parser.tasks import _parse_rfq_files_internal, _generate_estimate_internal
            
            # Run parsing synchronously
            result = _parse_rfq_files_internal(project.id)
            
            logger.info(f"Parse result: {result}")
            
            # If parsing succeeded, ensure estimation runs
            if result.get("status") == "success" and result.get("extracted_data"):
                try:
                    # Try to run estimation task
                    estimate_result = _generate_estimate_internal(
                        project.id, 
                        result.get("extracted_data", [])
                    )
                    logger.info(f"Estimation completed: {estimate_result}")
                except Exception as est_error:
                    import traceback
                    logger.error(f"Estimation failed: {est_error}")
                    logger.error(traceback.format_exc())
            elif result.get("status") in ["no_files", "parse_failed"]:
                # Even if parsing failed, create an estimate with default values
                logger.info("Creating estimate with default values due to parse failure")
                try:
                    default_data = [{
                        "project_type": "warehouse",
                        "tonnage": 500,
                        "steel_grade": "S275JR",
                        "surface_treatment": "blast_prime",
                        "connections_count": 3000,
                        "distance_km": 100,
                        "surface_area_m2": 4000,
                        "site_location": "",
                        "notes": ["Unable to extract data from files. Using default values."],
                        "boq_items": []
                    }]
                    estimate_result = _generate_estimate_internal(project.id, default_data)
                    logger.info(f"Estimation completed with defaults: {estimate_result}")
                except Exception as est_error:
                    import traceback
                    logger.error(f"Default estimation failed: {est_error}")
                    logger.error(traceback.format_exc())
            else:
                logger.warning(f"Parse did not return success or extracted_data: {result}")
            
            return JsonResponse({
                "success": True,
                "message": _("AI parsing and estimation completed!"),
                "status": result.get("status", "completed"),
                "rfq_id": rfq.pk
            })
        except Exception as sync_error:
            import traceback
            logger.error(f"Synchronous parse failed: {sync_error}")
            logger.error(traceback.format_exc())
            return JsonResponse({
                "success": False,
                "message": _("Parsing failed: {error}").format(error=str(sync_error)),
            }, status=500)


@require_GET
def estimate_case(request: HttpRequest) -> TemplateResponse:
    """Display estimation case studies and examples."""
    from steelquote.estimation.models import Estimate
    
    # Get recent estimates for case studies
    recent_estimates = Estimate.objects.select_related('project', 'project__client').order_by('-created_at')[:6]
    
    # Sample case studies if no real data
    case_studies = [
        {
            "title": _("Dubai Logistics Hub - Warehouse Construction"),
            "description": _("500-ton steel structure with galvanized finish"),
            "tonnage": 500,
            "total_cost": 2850000,
            "margin": 15.2,
            "duration": _("8 weeks"),
            "status": "completed",
            "icon": "warehouse"
        },
        {
            "title": _("Marina Skywalk - Pedestrian Bridge"),
            "description": _("Suspension bridge with architectural steel elements"),
            "tonnage": 180,
            "total_cost": 4200000,
            "margin": 18.7,
            "duration": _("12 weeks"),
            "status": "in_progress",
            "icon": "bridge"
        },
        {
            "title": _("Expo Assembly Plant - Industrial Facility"),
            "description": _("Large span portal frames with crane rails"),
            "tonnage": 1200,
            "total_cost": 8500000,
            "margin": 12.8,
            "duration": _("16 weeks"),
            "status": "completed",
            "icon": "factory"
        }
    ]
    
    context = {
        "breadcrumbs_items": [
            {"label": _("Estimation")},
            {"label": _("Case Studies")}
        ],
        "case_studies": case_studies,
        "recent_estimates": recent_estimates,
        "stats": {
            "total_projects": Estimate.objects.count(),
            "avg_margin": 15.2,
            "total_value": sum(e.grand_total for e in recent_estimates) if recent_estimates else 0,
            "success_rate": 87.5
        }
    }
    
    return TemplateResponse(request, "estimation/case_studies.html", context)
