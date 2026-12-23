"""Convert the HTML of the GeoNode 4 metadata text fields to plain text."""
import re
from html import unescape

from bs4 import BeautifulSoup
from django.db import migrations

FIELDS = (
    'abstract',
    'purpose',
    'supplemental_information',
    'data_quality_statement',
    'constraints_other',
    'attribution',
)

# Same check as geonode.metadata.handlers.meta.CleanupHandler
HTML_LIKE_PATTERN = re.compile(r'<\s*/?\s*[a-zA-Z][^>]*>')
DANGEROUS_TAGS = ('script', 'style', 'noscript', 'iframe', 'object', 'embed')
PARAGRAPH_TAGS = (
    'p', 'div', 'h1', 'h2', 'h3', 'h4', 'h5', 'h6',
    'blockquote', 'pre', 'table', 'ul', 'ol'
)
LINE_TAGS = ('li', 'tr')


def html_to_text(value):
    """Return the plain text of value, or None when it has no HTML."""
    normalized = unescape(value)
    if not HTML_LIKE_PATTERN.search(normalized):
        return None

    soup = BeautifulSoup(normalized, 'html.parser')
    for tag in soup(DANGEROUS_TAGS):
        tag.decompose()
    for tag in soup('br'):
        tag.replace_with('\n')
    for tag in soup(LINE_TAGS):
        if tag.name == 'li':
            tag.insert(0, '- ')
        tag.append('\n')
    for tag in soup(PARAGRAPH_TAGS):
        tag.insert(0, '\n\n')
        tag.append('\n\n')

    text = soup.get_text().replace('\xa0', ' ')
    lines = [re.sub(r'[ \t]+', ' ', line).strip() for line in text.split('\n')]
    text = re.sub(r'\n{3,}', '\n\n', '\n'.join(lines))
    return text.strip()


def convert(apps, schema_editor):
    ResourceBase = apps.get_model('base', 'ResourceBase')
    resources = ResourceBase.objects.only('pk', *FIELDS).order_by('pk')
    for resource in resources.iterator():
        changes = {}
        for field in FIELDS:
            value = getattr(resource, field)
            if not value:
                continue
            text = html_to_text(value)
            if text is not None and text != value:
                changes[field] = text
        if changes:
            ResourceBase.objects.filter(pk=resource.pk).update(**changes)


class Migration(migrations.Migration):
    dependencies = [
        ('delft', '0011_resourcebaseextension_collaborator_groups'),
        ('base', '0100_migrate_extrametadata_to_sparsefields'),
    ]

    operations = [
        migrations.RunPython(convert, migrations.RunPython.noop),
    ]
