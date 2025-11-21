import hashlib
import json
import os
import re
import subprocess
from sendgrid import SendGridAPIClient
from pathlib import Path


def hash_file(filepath):
    hasher = hashlib.sha256()
    with open(filepath, 'rb') as f:
        for chunk in iter(lambda: f.read(8192), b''):
            hasher.update(chunk)
    return hasher.hexdigest()


root = Path(__file__).parent
output_dir = root / 'output'
TEMPLATE_VERSION_NAME = 'latest'

output_hash = {}
output_cache = {}
template_sg_ids = {}
template_sg_version_ids = {}

# Source cache loading
try:
    with open('output_cache.json', 'r') as f:
        output_cache = json.load(f)
except Exception as e:
    print(f'Error reading source cache: {e}')
    output_cache = {}


sg = SendGridAPIClient(os.environ.get('SENDGRID_API_KEY'))

# Query SendGrid for template ids
params = {"generations": "dynamic", "page_size": 10}
count = 0

while True:    
    response = sg.client.templates.get(query_params=params)
    response_json = json.loads(response.body.decode('utf-8'))

    for template in response_json['result']:
        template_sg_ids[template['name']] = template['id']
        count += 1

        for version in template['versions']:
            if version['name'] == TEMPLATE_VERSION_NAME:
                template_sg_version_ids[template['name']] = version['id']
                break

    if 'next' in response_json['_metadata']:
        params['page_token'] = re.search(r'page_token=([^&]+)', response_json['_metadata']['next']).group(1)
        continue
    else:
        break
print(f'Retreived {count} templates from SendGrid.')


# Process MJML files
for file_mjml in (root / 'src').glob('*.mjml'):
    print(f'Processing {file_mjml.stem}...')

    os.makedirs(output_dir, exist_ok=True)
    output_file = output_dir / file_mjml.with_suffix('.html')

    # Compile MJML to HTML
    try:
        result = subprocess.run(['mjml', file_mjml, '-o', output_file, '--config.minify', 'true'], capture_output=True, text=True)
        print(result)
    except Exception as e:
        print(f'Error running mjml: {e}')

    # Conditionally patch SendGrid templates
    output_hash[file_mjml.stem] = hash_file(output_file)

    if file_mjml.stem in output_cache and output_hash[file_mjml.stem] == output_cache[file_mjml.stem]:
        print(f'No html changes detected for {file_mjml.stem}, skipping...')
        continue
    else:
        # Update SendGrid template
        html_content = ''
        with open(output_file, 'r') as f:
            html_content = f.read()

        if not html_content:
            print(f'Error HTML content is empty for {file_mjml.stem}')
            continue

        version_data = {
            "name": TEMPLATE_VERSION_NAME,
            "html_content": html_content,
            "subject": file_mjml.stem,
            "editor": "code"
        }

        if file_mjml.stem not in template_sg_ids:
            # Create new transactional template
            template_data = {
                "name": file_mjml.stem,
                "generation": "dynamic"
            }
            response = sg.client.templates.post(request_body=template_data)
            print(f'Created new SendGrid template {file_mjml.stem} with status code {response.status_code}')
            template_sg_ids[file_mjml.stem] = json.loads(response.body.decode('utf-8'))['id']
        
        if file_mjml.stem in template_sg_version_ids:
            # Update existing transactional template version
            del version_data['editor'] # Otherwise SendGrid returns 400 Bad Request

            response = (
                sg.client.templates._(template_sg_ids[file_mjml.stem])
                .versions._(template_sg_version_ids[file_mjml.stem])
                .patch(request_body=version_data)
            )
            print(f'Updated SendGrid template {file_mjml.stem} with status code {response.status_code}')
        else:
            # Create new transactional template version
            response = sg.client.templates._(template_sg_ids[file_mjml.stem]).versions.post(request_body=version_data)
            print(f'Created new SendGrid template version latest with status code {response.status_code}')


# Source cache writing
with open('output_cache.json', 'w') as f:
    try:
        json.dump(output_hash, f, indent=2)
    except Exception as e:
        print(f'Error writing source cache: {e}')
        

if __name__ == '__main__':
    pass
