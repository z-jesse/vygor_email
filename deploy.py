import hashlib
import json
import os
import re
import subprocess
from sendgrid import SendGridAPIClient
from pathlib import Path


def hash_content(html_path, subject):
    hasher = hashlib.sha256()
    with open(html_path, 'rb') as f:
        for chunk in iter(lambda: f.read(8192), b''):
            hasher.update(chunk)
    hasher.update(b'\x00')
    hasher.update(subject.encode('utf-8'))
    return hasher.hexdigest()


root = Path(__file__).parent
mjml_cmd = 'mjml.cmd' if os.name == 'nt' else 'mjml'
output_dir = root / 'output'
TEMPLATE_VERSION_NAME = 'latest'

output_cache = {}
template_sg_ids = {}
template_sg_version_ids = {}

# Source cache loading
try:
    with open(root / 'output_cache.json', 'r') as f:
        output_cache = json.load(f)
except Exception as e:
    print(f'Error reading source cache: {e}')

# Seed with previous cache so templates we don't push (offline, skipped, or failed)
# keep their prior hash instead of poisoning the cache.
output_hash = dict(output_cache)

# Subject line loading
try:
    with open(root / 'subject.json', 'r') as f:
        subjects = json.load(f)
except Exception as e:
    print(f'Error reading subject.json: {e}')
    subjects = {}


sg = SendGridAPIClient(os.environ.get('SENDGRID_API_KEY'))

# Query SendGrid for template ids
offline = False
try:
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
except Exception as e:
    print(f'Could not reach SendGrid, running in offline mode: {e}')
    offline = True


# Process MJML files
for file_mjml in (root / 'src').glob('**/*.mjml'):
    print(f'Processing {file_mjml}...')

    relative_path = file_mjml.relative_to(root / 'src')
    output_file = output_dir / relative_path.with_suffix('.html')
    os.makedirs(output_file.parent, exist_ok=True)

    # Compile MJML to HTML
    try:
        result = subprocess.run([mjml_cmd, file_mjml, '-o', output_file, '--config.minify', 'true'], capture_output=True, text=True)
        if result.returncode != 0:
            print(f'Error compiling {file_mjml.stem}: {result.stderr}')
            continue
    except Exception as e:
        print(f'Error running mjml: {e}')
        continue

    # Conditionally patch SendGrid templates
    template_key = relative_path.with_suffix('').as_posix()
    if file_mjml.stem not in subjects:
        print(f'Warning: no subject defined in subject.json for {file_mjml.stem}')
    subject = subjects.get(file_mjml.stem, '')
    new_hash = hash_content(output_file, subject)

    if offline:
        continue

    if output_cache.get(template_key) == new_hash:
        print(f'No changes detected for {template_key}, skipping...')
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
            "subject": subject,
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

        output_hash[template_key] = new_hash


# Source cache writing
with open(root / 'output_cache.json', 'w') as f:
    try:
        json.dump(output_hash, f, indent=2)
    except Exception as e:
        print(f'Error writing source cache: {e}')
        

if __name__ == '__main__':
    pass
