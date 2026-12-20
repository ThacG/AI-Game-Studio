import sqlite3, unicodedata
def connect(path):
    db=sqlite3.connect(path)
    db.executescript("""
    CREATE TABLE IF NOT EXISTS tickets(id INTEGER PRIMARY KEY, kind TEXT, body TEXT, norm TEXT,
        state TEXT DEFAULT 'pending', UNIQUE(kind,norm));
    CREATE TABLE IF NOT EXISTS votes(ticket INTEGER, voter TEXT, UNIQUE(ticket,voter));
    """)
    from ai_hub import migrate
    migrate(db)
    return db

def submit(db,kind,body,user):
    body=" ".join(body.split())
    key=" ".join(unicodedata.normalize("NFKC",body).casefold().split()).strip(" .!?")
    if not key or len(body)>250:
        raise ValueError
    with db:
        db.execute("INSERT OR IGNORE INTO tickets(kind,body,norm) VALUES(?,?,?)",(kind,body,key))
        i,state=db.execute("SELECT id,state FROM tickets WHERE kind=? AND norm=?",(kind,key)).fetchone()
        db.execute("INSERT OR IGNORE INTO votes VALUES(?,?)",(i,str(user)))
        n=db.execute("SELECT count(*) FROM votes WHERE ticket=?",(i,)).fetchone()[0]
    return i,state,n

def review(db,i,state,actor,owner):
    if actor!=owner or state not in ('accepted','declined'):
        return False
    with db:
        return db.execute("UPDATE tickets SET state=? WHERE id=? AND state='pending'",(state,i)).rowcount==1

def top(db,state):
    return db.execute("""SELECT id,kind,body,count(*) AS n FROM tickets JOIN votes ON ticket=id
        WHERE state=? GROUP BY id ORDER BY n DESC,id LIMIT 5""",(state,)).fetchall()

def check():
    db=connect(':memory:')
    assert submit(db,'idea','Giant   Chicken!',12)==(1,'pending',1)
    assert submit(db,'idea','giant chicken',12)[2]==1
    assert submit(db,'idea','GIANT CHICKEN',13)[2]==2
    assert submit(db,'bug','giant chicken',12)[0]!=1
    assert top(db,'pending')[0][3]==2
    assert not review(db,1,'accepted',13,12)
    assert review(db,1,'accepted',12,12)
    assert not review(db,1,'declined',12,12)
    assert top(db,'accepted')[0][0]==1
    print("Offline checks passed")
if __name__=='__main__':
    check()
