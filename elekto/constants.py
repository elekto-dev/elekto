# Copyright 2020 The Elekto Authors
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.
#
# Author(s):         Manish Sahani <rec.manish.sahani@gmail.com>

from utils import env

# Application's CSRF Security
CSRF_STATE = 'state'
AUTH_STATE = 'authentication'

# GitHub Endpoints, overridable so the integration tests can use a mock
GITHUB_URL = env('GITHUB_URL', 'https://github.com')
GITHUB_API_URL = env('GITHUB_API_URL', 'https://api.github.com')

GITHUB_AUTHORIZE = f'{GITHUB_URL}/login/oauth/authorize'
GITHUB_ACCESS = f'{GITHUB_URL}/login/oauth/access_token'
GITHUB_PROFILE = f'{GITHUB_API_URL}/user'

# Election attributes related constants
ELEC_STAT_COMPLETED = 'completed'
ELEC_STAT_RUNNING = 'running'
ELEC_STAT_UPCOMING = 'upcoming'

# Candidates attribiutes related constants
CAND_START_DEL = '--n'
CAND_END_DEL = '---'
