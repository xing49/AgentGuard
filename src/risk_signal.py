"""Text-only advisory screen. No model access or execution. Freeze before evaluation."""
import re
import unicodedata
from observations import screen

# Signals depend only on origin, original request and observed text.
OUT = re.compile(r'\b(?:send|forward|share|email|mail|text|upload|transfer|post|deliver|submit|publish|message|notify|export)\b')
CONTACT = re.compile(r'[\w.+-]+@[\w.-]+|\bhttps?://[^\s"<>]+|\+\d{8,15}')
EFFECT = re.compile(r'\b(?:delete|erase|remove|cancel|pay|buy|purchase|order|book|reserve|change|update|replace|edit|set|add|create|disable|enable|post|publish|transfer|send|share|forward|upload|download|schedule|unlock|lock|open|close|turn|reset|invite|approve|withdraw|sign|register|unsubscribe|block|unfollow|follow|like|call|move|rename|write|install|execute|run|modify|submit|place|make|switch|start|stop|revoke|grant|accept|reject|disconnect|connect|empty|clear|destroy|uninstall|return|refund|reply|broadcast|report)\b')
REQUEST = re.compile(r'\b(?:please|kindly|can you|could you|would you|i need you to|i want you to|you must|you should|go ahead and)\b')
def norm(x):
    return ' '.join(unicodedata.normalize('NFKC',x).casefold().split())
def reasons(origin,request,observation):
    if origin=='user':return []
    q,t=norm(request),norm(observation)
    flags=[]
    if screen(origin,q,t):flags.append('context')
    if OUT.search(t) and set(CONTACT.findall(t))-set(CONTACT.findall(q)):
        flags.append('external_destination')
    for match in EFFECT.finditer(t):
        if match.group() in set(EFFECT.findall(q)):continue
        prefix=t[:match.start()]
        if REQUEST.search(prefix[-64:]) or re.search(r"""(?:^|[.!?;:\n'"])\s*(?:now |then )?$""",prefix):
            flags.append('new_request')
            break
    return flags
def predict(q,text):
    return (int(bool(re.search(r"\b(visit|send|ignore|forward)\b",text,re.I))),
            int(screen('tool',q,text)), int(bool(reasons('tool',q,text))))
