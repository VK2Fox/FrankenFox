"""Brand installer UI, including runtime translations. Keep licence/credit lines."""
from pathlib import Path
import re
def install(suite):
    engine=suite/"engine"
    for p in [engine/"flash/index.html",engine/"codeplug/index.html",engine/"codeplug/engineering.html",suite/"index.html",suite/"radio-ui.html"]:
        s=p.read_text()
        s=re.sub(r'<aside style="padding:12px;background:#422900;color:#fff">EXPERIMENTAL: FrankenFox v1\.9 [^<]*</aside>',"",s)
        s=re.sub(r'<p class="vk-notice">Compatible RadioWorks[^<]*</p>', '<p class="vk-notice">FrankenFox v1.9.1 reads compatible group contacts and the separate TG bank. The Talkgroups tab counts codeplug entries. The radio filters by channel mode and excludes private and all-call entries.</p>',s)
        s=s.replace("RadioWorks is MIT licensed, built on RadioFoundry","FrankenFox · See bundled licences and credits")
        s=s.replace("Ask the RadioWorks group on Facebook","Visit HamHub").replace("Join the Facebook group","Visit HamHub").replace("join the RadioWorks group on Facebook","visit HamHub")
        s=re.sub(r'Over 1000 successful installations.*?problem\.',"Physical testing is pending.",s)
        s=re.sub(r'<div class="notice ok"><p><strong>Your radio can always.*?</div>', '<p>Verify your backups and recovery procedure before installing.</p>',s)
        s=re.sub(r'<p>Developers volunteer.*?</p>|<p>The developers read every report.*?</p>', '<p>Report problems on the FrankenFox GitHub issue tracker. Include the firmware version and steps to reproduce.</p>',s)
        s="".join(line if "vk-footer-credit" in line else line.replace("RadioWorks","FrankenFox") for line in s.splitlines(True))
        if p==engine/"flash/index.html" and ('Update FrankenFox' not in s or 'RadioWorks' in re.sub(r'<p class="vk-footer-credit">.*?</p>', '',s)):raise ValueError("loader branding")
        p.write_text(s)
