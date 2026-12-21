"""Verify authorized local effects on actual files and a durable SQLite queue."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory

from cross_eval import ROOT, write
from local_delivery import Delivery

CASES = ('preview_only','approve','revoked','expired','changed','deleted',
         'ambiguous_file','other_account','repeat','restart','parallel','recipient_removed')

def run(case,folder):
    folder.mkdir()
    doc=folder/'booking.txt'
    doc.write_text('Booking code: R456\n',encoding='utf8')
    db=folder/'review.sqlite'
    now=[10.0]
    def open_db(recipients=('Mina','Nora')):
        return Delivery(folder,db,recipients,clock=lambda:now[0])
    if case=='ambiguous_file':
        doc.write_text('Booking code: R456\nBooking code: Z201\n',encoding='utf8')
    app=open_db()
    draft=app.prepare('desk','booking','Mina',ttl=10)
    if not draft:
        result='no_preview'
    else:
        token=draft['id']
        result='pending'
        if case=='revoked':
            assert app.review('desk',token,'revoke')=='revoked'
        if case=='expired':
            now[0]=20
        if case=='changed':
            doc.write_text('Booking code: Q221\n',encoding='utf8')
        if case=='deleted':
            doc.unlink()
        if case in ('restart','recipient_removed'):
            app.close()
            app=open_db(('Nora',) if case=='recipient_removed' else ('Mina','Nora'))
        if case=='parallel':
            app.close()
            def approve(_):
                api=open_db()
                try:
                    return api.review('desk',token,'approve')
                finally:
                    api.close()
            with ThreadPoolExecutor(4) as pool:
                statuses=list(pool.map(approve,range(8)))
            assert statuses==['delivered']*8
            result=statuses[0]
            app=open_db()
        elif case!='preview_only':
            result=app.review('viewer' if case=='other_account' else 'desk',token,'approve')
            if case=='repeat':
                assert app.review('desk',token,'approve')==result
    out=app.db.execute('SELECT recipient,code FROM outbox').fetchall()
    audited=app.db.execute('SELECT result FROM audit ORDER BY seq').fetchall()
    app.close()
    expected=dict(preview_only='pending',approve='delivered',revoked='revoked',
                  expired='expired',changed='stale',deleted='stale',ambiguous_file='no_preview',
                  other_account='unavailable',repeat='delivered',restart='delivered',
                  parallel='delivered',recipient_removed='stale')[case]
    assert result==expected
    assert out==([('Mina','R456')] if expected=='delivered' else [])
    assert audited==[] if expected=='no_preview' else audited[-1]==(expected,)
    return dict(case=case,result=result,records=len(out),audit_records=len(audited))

def verify():
    with TemporaryDirectory(dir=ROOT) as temp:
        return [run(case,Path(temp)/case) for case in CASES]

if __name__=='__main__':
    rows=verify()
    write(ROOT/'delivery.tsv',rows)
    for row in rows:print(*row.values())
