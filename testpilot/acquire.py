"""Public GitHub HTTPS archive import. No account connection, git auth or credentials."""
import re,urllib.request,urllib.parse,pathlib
from .project import acquire
def github_archive(repo,branch,dest):
    m=re.fullmatch(r'https://github\.com/([\w.-]+)/([\w.-]+?)(?:\.git)?/?',repo.strip())
    if not m:raise ValueError('Use https://github.com/owner/repository only')
    if not branch or not re.fullmatch(r'[\w./-]{1,100}',branch) or '..' in branch.split('/'):raise ValueError('Invalid branch')
    url=f'https://codeload.github.com/{m[1]}/{m[2]}/zip/refs/heads/{urllib.parse.quote(branch,safe="/")}'
    # Source data only. Server follows official GitHub redirect; max 50 MB.
    req=urllib.request.Request(url,headers={'User-Agent':'TestPilotAI-public-import'})
    with urllib.request.urlopen(req,timeout=35) as res:
        if urllib.parse.urlparse(res.geturl()).hostname not in ('codeload.github.com','github.com'):raise ValueError('Unexpected archive redirect')
        raw=res.read(50_000_001)
    if len(raw)>50_000_000:raise ValueError('Archive exceeds 50 MB')
    p=pathlib.Path(dest)/'public-github.zip';p.write_bytes(raw)
    return p
