import os, urllib.request, urllib.error, json
from dotenv import load_dotenv

load_dotenv('.env')

req = urllib.request.Request('https://api.github.com/repos/Ammra082/agent-test-repo/git/refs', method='POST')
req.add_header('Authorization', 'Bearer ' + os.getenv('GITHUB_TOKEN'))
req.add_header('Accept', 'application/vnd.github+json')
req.add_header('X-GitHub-Api-Version', '2022-11-28')

data = json.dumps({
    'ref': 'refs/heads/codex/review-9db94a0f',
    'sha': 'ed787d4108c56ab14a87c577d068b46fc9a0bd1d'
}).encode('utf-8')

req.add_header('Content-Type', 'application/json')
req.add_header('Content-Length', len(data))

try:
    res = urllib.request.urlopen(req, data=data)
    print('Success:', res.read())
except urllib.error.HTTPError as e:
    print('HTTP Error:', e.code)
    print('Body:', e.read().decode('utf-8'))
