# -*- coding: utf-8 -*-
#
# Copyright (C) GrimoireLab Contributors
#
# This program is free software; you can redistribute it and/or modify
# it under the terms of the GNU General Public License as published by
# the Free Software Foundation; either version 3 of the License, or
# (at your option) any later version.
#
# This program is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE. See the
# GNU General Public License for more details.
#
# You should have received a copy of the GNU General Public License
# along with this program. If not, see <http://www.gnu.org/licenses/>.
#

import json
import os
import sys
import unittest

if '..' not in sys.path:
    sys.path.insert(0, '..')

from cereslib.events.events import Git


PERCEVAL_REPO = 'https://github.com/chaoss/grimoirelab-perceval'
ELK_REPO = 'https://github.com/chaoss/grimoirelab-elk'


class MockGitEnrich:
    """Implements the methods of GrimoireELK's GitEnrich used by the Git eventizer"""

    def __init__(self, projects):
        # Project data of each repository, as returned by `Enrich.get_item_project`
        self.projects = projects

    def get_item_project(self, item):
        return self.projects[item['origin']]

    def get_grimoire_fields(self, creation_date, item_name):
        return {'grimoire_creation_date': creation_date}

    def get_item_sh(self, item):
        return {}

    def get_sh_identity(self, item, identity_field):
        return {}

    def get_identity_domain(self, identity):
        return None


class TestGitEvents(unittest.TestCase):
    """Unit tests for the Git eventizer"""

    def setUp(self):
        tests_dir = os.path.dirname(os.path.realpath(__file__))
        with open(os.path.join(tests_dir, 'data/events/git.json')) as f:
            self.items = json.load(f)

        # Move the last commits to another repository, from a different project
        for item in self.items[4:]:
            item['origin'] = ELK_REPO

    def test_project_custom_metadata(self):
        """Check whether the custom metadata of each project is added to its events"""

        projects = {
            PERCEVAL_REPO: {
                'project': 'perceval',
                'project_1': 'perceval',
                'cm_program': 'GrimoireLab',
                'cm_language': 'Python'
            },
            ELK_REPO: {
                'project': 'elk',
                'project_1': 'elk',
                'cm_program': 'GrimoireLab'
            }
        }
        events = Git(self.items, MockGitEnrich(projects))

        for granularity in (1, 2):
            events_df = events.eventize(granularity)

            self.assertEqual(set(events_df['repository']), {PERCEVAL_REPO, ELK_REPO})
            self.assertIn('cm_program', events_df)
            self.assertIn('cm_language', events_df)
            self.assertNotIn(Git.CUSTOM_METADATA, events_df)

            for _, event in events_df.iterrows():
                project = projects[event['repository']]
                self.assertEqual(event['project'], project['project'])
                self.assertEqual(event['cm_program'], 'GrimoireLab')
                # Projects without a metadata field leave it empty, not NaN
                self.assertIs(event['cm_language'], project.get('cm_language'))

    def test_no_custom_metadata(self):
        """Check whether no metadata columns are added when projects have none"""

        projects = {
            PERCEVAL_REPO: {'project': 'perceval', 'project_1': 'perceval'},
            ELK_REPO: {'project': 'elk', 'project_1': 'elk'}
        }
        events = Git(self.items, MockGitEnrich(projects))

        events_df = events.eventize(2)

        self.assertFalse(events_df.empty)
        self.assertEqual([column for column in events_df.columns if column.startswith('cm_')], [])
        self.assertNotIn(Git.CUSTOM_METADATA, events_df)
        self.assertListEqual(list(events_df['project'].unique()), ['perceval', 'elk'])


if __name__ == "__main__":
    unittest.main(verbosity=2)
