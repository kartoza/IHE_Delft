import json
import os

from django.core import serializers
from django.core.files import File
from django.core.management import call_command
from django.core.management.base import BaseCommand
from django.db import transaction

from geonode.base.models import HierarchicalKeyword, Region

from delft.models.extensions import (
    HierarchicalKeywordExtension, RegionExtension
)

FIXTURES_DIR = os.path.join(
    os.path.dirname(
        os.path.dirname(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        )
    ),
    'fixtures'
)
IMAGES_DIR = os.path.join(FIXTURES_DIR, 'images')
INITIAL_DATA = 'initial_data.json'
INITIAL_DELFT_DATA = 'initial_delft_data.json'
KEYWORD_MODEL = 'base.hierarchicalkeyword'


class Command(BaseCommand):
    help = (
        'Restore initial data: load initial_data and initial_delft_data '
        'fixtures and set the icons from fixtures/images.'
    )

    def handle(self, *args, **options):
        with transaction.atomic():
            self.load_fixtures()
            self.rebuild_regions()
            self.set_icons()
        self.stdout.write(self.style.SUCCESS('Initial data restored.'))

    def load_fixtures(self):
        self.stdout.write(f'Loading {INITIAL_DATA}...')
        call_command(
            'loaddata', os.path.join(FIXTURES_DIR, INITIAL_DATA),
            stdout=self.stdout
        )

        self.stdout.write(f'Loading {INITIAL_DELFT_DATA}...')
        with open(os.path.join(FIXTURES_DIR, INITIAL_DELFT_DATA)) as f:
            data = json.load(f)
        keywords = [obj for obj in data if obj['model'] == KEYWORD_MODEL]
        others = [obj for obj in data if obj['model'] != KEYWORD_MODEL]

        self.load_keywords(keywords)
        for obj in serializers.deserialize('json', json.dumps(others)):
            obj.save()
        self.stdout.write(f'Installed {len(others)} object(s).')

    def load_keywords(self, keywords):
        """Restore keywords by pk, keeping the current tree."""
        parent_pks = {}
        pk_by_path = {obj['fields']['path']: obj['pk'] for obj in keywords}
        for obj in keywords:
            fields = obj['fields']
            parent_path = fields['path'][:-HierarchicalKeyword.steplen]
            parent_pks[obj['pk']] = pk_by_path.get(parent_path)

        created = updated = 0
        for obj in sorted(keywords, key=lambda o: o['fields']['depth']):
            fields = obj['fields']
            keyword = HierarchicalKeyword.objects.filter(pk=obj['pk']).first()
            if keyword:
                keyword.name = fields['name']
                keyword.slug = fields['slug']
                keyword.save(update_fields=['name', 'slug'])
                updated += 1
                continue

            values = {
                'pk': obj['pk'], 'name': fields['name'], 'slug': fields['slug']
            }
            parent_pk = parent_pks[obj['pk']]
            if parent_pk:
                HierarchicalKeyword.objects.get(pk=parent_pk).add_child(**values)
            else:
                HierarchicalKeyword.add_root(**values)
            created += 1

        # Keep the tree sorted by name after renames
        HierarchicalKeyword.fix_tree(fix_paths=True)
        self.stdout.write(
            f'Keywords: {updated} updated, {created} created.'
        )

    def rebuild_regions(self):
        """Fixture regions have placeholder tree fields, so rebuild the tree."""
        self.stdout.write('Rebuilding region tree...')
        Region.objects.rebuild()

    def set_icons(self):
        if not os.path.isdir(IMAGES_DIR):
            self.stdout.write(self.style.WARNING(f'{IMAGES_DIR} not found.'))
            return

        extensions = {}
        for extension in HierarchicalKeywordExtension.objects.select_related(
                'keyword'
        ):
            extensions[extension.keyword.name] = extension
        for extension in RegionExtension.objects.select_related('region'):
            extensions[extension.region.name] = extension

        for filename in sorted(os.listdir(IMAGES_DIR)):
            path = os.path.join(IMAGES_DIR, filename)
            name = os.path.splitext(filename)[0]
            extension = extensions.get(name)
            if not extension:
                self.stdout.write(self.style.WARNING(
                    f'Icon {filename}: no keyword or region named "{name}".'
                ))
                continue
            if not os.path.getsize(path):
                self.stdout.write(self.style.WARNING(
                    f'Icon {filename}: file is empty, skipped.'
                ))
                continue
            with open(path, 'rb') as image:
                extension.icon.save(filename, File(image), save=True)
            self.stdout.write(f'Icon {filename}: set to "{name}".')
