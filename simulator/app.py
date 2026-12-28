"""SALAYTA private game-state simulator.
Offline only: no Free Fire/Garena connections, packet crafting, or live-account actions.
"""
from flask import Flask, jsonify, request, render_template_string
import sqlite3, os, json, time, uuid, hmac, ipaddress
from pathlib import Path

BASE = Path(__file__).resolve().parent
DB_PATH = Path(os.environ.get("SALAYTA_SIM_DB", BASE / "salayta_sim.db"))
app = Flask(__name__)
ALLOWED_ORIGINS = {x.strip() for x in os.environ.get('SALAYTA_ALLOWED_ORIGINS', '').split(',') if x.strip()}
ADMIN_TOKEN = os.environ.get('SALAYTA_ADMIN_TOKEN', '')

@app.before_request
def protect_api():
    if not request.path.startswith('/api/') or request.path == '/api/health' or request.method == 'OPTIONS':
        return None
    origin = request.headers.get('Origin')
    if origin and origin not in ALLOWED_ORIGINS:
        return jsonify(error='Origin غير مسموح'), 403
    try:
        is_local = (ipaddress.ip_address(request.remote_addr or '127.0.0.1').is_loopback and request.host.split(':')[0] in ('127.0.0.1', 'localhost', '::1'))
    except ValueError:
        is_local = False
    if not is_local and (not ADMIN_TOKEN or not hmac.compare_digest(request.headers.get('X-SALAYTA-TOKEN', ''), ADMIN_TOKEN)):
        return jsonify(error='يلزم رمز إدارة صحيح للوصول عن بُعد'), 401

@app.after_request
def cors_headers(response):
    origin = request.headers.get('Origin')
    if origin and origin in ALLOWED_ORIGINS:
        response.headers['Access-Control-Allow-Origin'] = origin
        response.headers['Vary'] = 'Origin'
        response.headers['Access-Control-Allow-Headers'] = 'Content-Type, X-SALAYTA-TOKEN'
        response.headers['Access-Control-Allow-Methods'] = 'GET, POST, DELETE, OPTIONS'
    return response

@app.route('/api/<path:unused>', methods=['OPTIONS'])
def api_preflight(unused):
    return ('', 204)
SCHEMA = """
CREATE TABLE IF NOT EXISTS players(id TEXT PRIMARY KEY,nickname TEXT NOT NULL,level INTEGER NOT NULL DEFAULT 1,status TEXT NOT NULL DEFAULT 'online',created_at INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS rooms(id TEXT PRIMARY KEY,name TEXT NOT NULL,capacity INTEGER NOT NULL DEFAULT 4,status TEXT NOT NULL DEFAULT 'waiting',created_at INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS room_members(room_id TEXT NOT NULL,player_id TEXT NOT NULL,joined_at INTEGER NOT NULL,PRIMARY KEY(room_id,player_id),FOREIGN KEY(room_id) REFERENCES rooms(id) ON DELETE CASCADE,FOREIGN KEY(player_id) REFERENCES players(id) ON DELETE CASCADE);
CREATE TABLE IF NOT EXISTS clans(id TEXT PRIMARY KEY,name TEXT NOT NULL,tag TEXT NOT NULL,created_at INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS events(id INTEGER PRIMARY KEY AUTOINCREMENT,kind TEXT NOT NULL,details TEXT NOT NULL,created_at INTEGER NOT NULL);
"""
def db():
    con=sqlite3.connect(DB_PATH); con.row_factory=sqlite3.Row
    con.execute("PRAGMA foreign_keys=ON"); return con
def init_db():
    with db() as con: con.executescript(SCHEMA)
def event(con,kind,details):
    con.execute("INSERT INTO events(kind,details,created_at) VALUES(?,?,?)",(kind,json.dumps(details,ensure_ascii=False),int(time.time())))
def rd(row): return dict(row) if row else None

@app.get("/")
def home(): return render_template_string(PAGE)
@app.get("/api/health")
def health(): return jsonify(ok=True,service="SALAYTA Offline Simulator",mode="offline",remote_admin_token_required=True)
@app.get("/api/state")
def state():
    with db() as con:
        players=con.execute("SELECT * FROM players ORDER BY created_at DESC").fetchall()
        rooms=con.execute("SELECT * FROM rooms ORDER BY created_at DESC").fetchall()
        clans=con.execute("SELECT * FROM clans ORDER BY created_at DESC").fetchall()
        events=con.execute("SELECT * FROM events ORDER BY id DESC LIMIT 30").fetchall()
        room_data=[]
        for r in rooms:
            members=con.execute("SELECT p.id,p.nickname,p.level,p.status FROM room_members m JOIN players p ON p.id=m.player_id WHERE m.room_id=? ORDER BY m.joined_at",(r["id"],)).fetchall()
            item=rd(r); item["members"]=[rd(x) for x in members]; room_data.append(item)
        counts={"players":len(players),"rooms":len(rooms),"clans":len(clans),"events":con.execute("SELECT COUNT(*) FROM events").fetchone()[0]}
        return jsonify(counts=counts,players=[rd(x) for x in players],rooms=room_data,clans=[rd(x) for x in clans],events=[rd(x) for x in events])

@app.post("/api/players")
def add_player():
    d=request.get_json(silent=True) or {}; nick=str(d.get("nickname","")).strip()[:32]
    if not nick:return jsonify(error="nickname مطلوب"),400
    pid="local-"+uuid.uuid4().hex[:10]
    with db() as con:
        con.execute("INSERT INTO players VALUES(?,?,?,?,?)",(pid,nick,max(1,min(int(d.get("level",1)),100)),"online",int(time.time())))
        event(con,"player.created",{"player_id":pid,"nickname":nick})
    return jsonify(id=pid,nickname=nick),201
@app.delete("/api/players/<pid>")
def delete_player(pid):
    with db() as con:
        cur=con.execute("DELETE FROM players WHERE id=?",(pid,))
        if not cur.rowcount:return jsonify(error="اللاعب غير موجود"),404
        event(con,"player.deleted",{"player_id":pid})
    return jsonify(ok=True)

@app.post("/api/rooms")
def add_room():
    d=request.get_json(silent=True) or {}; name=str(d.get("name","")).strip()[:40]
    if not name:return jsonify(error="اسم الغرفة مطلوب"),400
    cap=max(2,min(int(d.get("capacity",4)),16)); rid="room-"+uuid.uuid4().hex[:8]
    with db() as con:
        con.execute("INSERT INTO rooms VALUES(?,?,?,?,?)",(rid,name,cap,"waiting",int(time.time())))
        event(con,"room.created",{"room_id":rid,"name":name,"capacity":cap})
    return jsonify(id=rid,name=name,capacity=cap),201
@app.post("/api/rooms/<rid>/join")
def join_room(rid):
    d=request.get_json(silent=True) or {}; pid=str(d.get("player_id",""))
    with db() as con:
        room=con.execute("SELECT * FROM rooms WHERE id=?",(rid,)).fetchone()
        player=con.execute("SELECT * FROM players WHERE id=?",(pid,)).fetchone()
        if not room or not player:return jsonify(error="الغرفة أو اللاعب غير موجود"),404
        n=con.execute("SELECT COUNT(*) FROM room_members WHERE room_id=?",(rid,)).fetchone()[0]
        exists=con.execute("SELECT 1 FROM room_members WHERE room_id=? AND player_id=?",(rid,pid)).fetchone()
        if not exists and n>=room["capacity"]:return jsonify(error="الغرفة ممتلئة"),409
        con.execute("INSERT OR IGNORE INTO room_members VALUES(?,?,?)",(rid,pid,int(time.time())))
        event(con,"room.player_joined",{"room_id":rid,"player_id":pid})
    return jsonify(ok=True)
@app.post("/api/rooms/<rid>/leave")
def leave_room(rid):
    d=request.get_json(silent=True) or {}; pid=str(d.get("player_id",""))
    with db() as con:
        cur=con.execute("DELETE FROM room_members WHERE room_id=? AND player_id=?",(rid,pid))
        if not cur.rowcount:return jsonify(error="العضوية غير موجودة"),404
        event(con,"room.player_left",{"room_id":rid,"player_id":pid})
    return jsonify(ok=True)
@app.delete("/api/rooms/<rid>")
def delete_room(rid):
    with db() as con:
        cur=con.execute("DELETE FROM rooms WHERE id=?",(rid,))
        if not cur.rowcount:return jsonify(error="الغرفة غير موجودة"),404
        event(con,"room.deleted",{"room_id":rid})
    return jsonify(ok=True)

@app.post("/api/clans")
def add_clan():
    d=request.get_json(silent=True) or {}; name=str(d.get("name","")).strip()[:40]; tag=str(d.get("tag","")).strip()[:8]
    if not name or not tag:return jsonify(error="الاسم والوسم مطلوبان"),400
    cid="clan-"+uuid.uuid4().hex[:8]
    with db() as con:
        con.execute("INSERT INTO clans VALUES(?,?,?,?)",(cid,name,tag,int(time.time())))
        event(con,"clan.created",{"clan_id":cid,"name":name,"tag":tag})
    return jsonify(id=cid,name=name,tag=tag),201
@app.delete("/api/clans/<cid>")
def delete_clan(cid):
    with db() as con:
        cur=con.execute("DELETE FROM clans WHERE id=?",(cid,))
        if not cur.rowcount:return jsonify(error="الفريق غير موجود"),404
        event(con,"clan.deleted",{"clan_id":cid})
    return jsonify(ok=True)
@app.post("/api/demo/reset")
def reset_demo():
    with db() as con:
        con.executescript("DELETE FROM room_members; DELETE FROM players; DELETE FROM rooms; DELETE FROM clans; DELETE FROM events;")
        event(con,"demo.reset",{"message":"تم تصفير بيانات المحاكاة"})
    return jsonify(ok=True)

PAGE = r"""<!doctype html><html lang="ar" dir="rtl"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>SALAYTA FF CONTROL</title><style>
:root{color-scheme:dark;--line:#273653;--txt:#edf3ff;--muted:#91a2bd}*{box-sizing:border-box}
body{margin:0;background:linear-gradient(140deg,#0b1020,#101a2d);color:var(--txt);font-family:system-ui,Arial;padding:20px}
main{max-width:1100px;margin:auto}header{display:flex;justify-content:space-between;align-items:center;gap:12px;flex-wrap:wrap}
h1{font-size:23px;margin:0}small,.muted{color:var(--muted)}.tag{border:1px solid #23617b;color:#8bdfff;padding:6px 10px;border-radius:20px}
.stats,.cols{display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:12px;margin:18px 0}
.card{background:#141d32;border:1px solid var(--line);border-radius:16px;padding:16px}.num{font-size:27px;font-weight:800}
input,button{font:inherit;border-radius:10px;padding:10px;border:1px solid var(--line);background:#0d1629;color:var(--txt);width:100%;margin:5px 0}
button{background:#123a55;border-color:#1d7197;cursor:pointer}.danger{background:#44212c;border-color:#79394a}
.item{border-top:1px solid var(--line);padding:10px 0;display:flex;justify-content:space-between;gap:10px;align-items:center;flex-wrap:wrap}
.item button{width:auto;padding:6px 10px}.actions{display:flex;gap:7px;flex-wrap:wrap}.actions>*{flex:1;min-width:100px}
h2{font-size:17px;margin:0 0 10px}.empty{color:var(--muted);padding:12px 0}
</style><main><header><div><h1>SALAYTA FF CONTROL</h1><small>لوحة إدارة المحاكاة الخاصة — بدون اتصال باللعبة</small></div><span class="tag">OFFLINE MODE</span></header>
<section class="stats" id="stats"></section><section class="cols">
<div class="card"><h2>إضافة لاعب تجريبي</h2><input id="nick" placeholder="اسم اللاعب"><input id="level" type="number" min="1" max="100" value="1"><button onclick="addPlayer()">إضافة لاعب</button><div id="players"></div></div>
<div class="card"><h2>إنشاء غرفة تجريبية</h2><input id="roomname" placeholder="اسم الغرفة"><input id="capacity" type="number" min="2" max="16" value="4"><button onclick="addRoom()">إنشاء غرفة</button><div id="rooms"></div></div>
<div class="card"><h2>إنشاء فريق تجريبي</h2><input id="clanname" placeholder="اسم الفريق"><input id="clantag" placeholder="الوسم"><button onclick="addClan()">إنشاء فريق</button><div id="clans"></div></div>
</section><div class="card"><div class="actions"><button onclick="refresh()">تحديث البيانات</button><button class="danger" onclick="resetDemo()">تصفير بيانات التجربة</button></div><h2>سجل الأحداث</h2><div id="events"></div></div>
<p class="muted">كل البيانات محلية داخل قاعدة بيانات SALAYTA. لا يتم إرسال أو استقبال أي حزم من Free Fire.</p></main>
<script>
async function api(u,m='GET',b){let r=await fetch(u,{method:m,headers:{'Content-Type':'application/json'},body:b?JSON.stringify(b):undefined});let d=await r.json();if(!r.ok)throw Error(d.error||'تعذر تنفيذ الطلب');return d}
function el(i){return document.getElementById(i)}function esc(s){return String(s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]))}
async function refresh(){try{let d=await api('/api/state');el('stats').innerHTML=Object.entries(d.counts).map(x=>'<div class="card"><small>'+x[0]+'</small><div class="num">'+x[1]+'</div></div>').join('');
el('players').innerHTML=d.players.map(p=>'<div class="item"><span>'+esc(p.nickname)+' <small>Lv.'+p.level+'</small></span><button class="danger" onclick="del(\'/api/players/'+p.id+'\')">حذف</button></div>').join('')||'<div class="empty">لا يوجد لاعبون</div>';
el('rooms').innerHTML=d.rooms.map(r=>'<div class="item"><span>'+esc(r.name)+' <small>'+r.members.length+'/'+r.capacity+'</small></span><div class="actions">'+d.players.filter(p=>!r.members.some(m=>m.id===p.id)).map(p=>'<button onclick="join(\''+r.id+'\',\''+p.id+'\')">ضم '+esc(p.nickname)+'</button>').join('')+'<button class="danger" onclick="del(\'/api/rooms/'+r.id+'\')">حذف</button></div><small>'+r.members.map(m=>esc(m.nickname)).join('، ')+'</small></div>').join('')||'<div class="empty">لا توجد غرف</div>';
el('clans').innerHTML=d.clans.map(c=>'<div class="item"><span>'+esc(c.name)+' <small>['+esc(c.tag)+']</small></span><button class="danger" onclick="del(\'/api/clans/'+c.id+'\')">حذف</button></div>').join('')||'<div class="empty">لا توجد فرق</div>';
el('events').innerHTML=d.events.map(e=>'<div class="item"><span>'+esc(e.kind)+' <small>'+esc(e.details)+'</small></span><small>'+new Date(e.created_at*1000).toLocaleString('ar')+'</small></div>').join('')||'<div class="empty">السجل فارغ</div>'}catch(e){alert(e.message)}}
async function addPlayer(){try{await api('/api/players','POST',{nickname:el('nick').value,level:+el('level').value});el('nick').value='';refresh()}catch(e){alert(e.message)}}
async function addRoom(){try{await api('/api/rooms','POST',{name:el('roomname').value,capacity:+el('capacity').value});el('roomname').value='';refresh()}catch(e){alert(e.message)}}
async function addClan(){try{await api('/api/clans','POST',{name:el('clanname').value,tag:el('clantag').value});el('clanname').value='';el('clantag').value='';refresh()}catch(e){alert(e.message)}}
async function join(r,p){try{await api('/api/rooms/'+r+'/join','POST',{player_id:p});refresh()}catch(e){alert(e.message)}}
async function del(u){try{await api(u,'DELETE');refresh()}catch(e){alert(e.message)}}
async function resetDemo(){if(confirm('سيتم حذف كل بيانات المحاكاة. متأكد؟')){await api('/api/demo/reset','POST',{});refresh()}}refresh();
</script></html>"""

# Offline-only utilities adapted from the supplied code samples.
@app.get("/api/integration/status")
def integration_status():
    from integration import status
    return jsonify(status())

@app.post("/api/lab/hex/decode")
def lab_decode_hex():
    from integration import decode_hex
    try:
        body = request.get_json(silent=True) or {}
        return jsonify(decode_hex(body.get("hex", "")))
    except (ValueError, TypeError) as exc:
        return jsonify({"error": str(exc)}), 400

@app.post("/api/lab/json/parse")
def lab_parse_json():
    from integration import parse_json_text
    try:
        body = request.get_json(silent=True) or {}
        return jsonify(parse_json_text(body.get("json", "")))
    except (ValueError, TypeError) as exc:
        return jsonify({"error": str(exc)}), 400

@app.get("/api/lab/color")
def lab_random_color():
    from integration import random_color
    return jsonify(random_color())


# Chat-command bot simulator. It accepts commands only for SALAYTA's local test players.
@app.post("/api/bot/command")
def bot_command():
    d=request.get_json(silent=True) or {}
    pid=str(d.get("player_id","")).strip()
    message=str(d.get("message","")).strip()
    if not pid or not message or len(message)>200:
        return jsonify(error="player_id والرسالة مطلوبان (حد الرسالة 200 حرف)"),400
    if not message.startswith("!"):
        return jsonify(ok=True,reply="اكتب !help لعرض الأوامر",executed=False)
    with db() as con:
        player=con.execute("SELECT id,nickname,level,status FROM players WHERE id=?",(pid,)).fetchone()
        if not player:
            return jsonify(error="هذا المعرّف غير مسجل كلاعب اختبار في SALAYTA"),404
        cmd=message.split()[0].lower()
        if cmd=="!help":
            reply="الأوامر المتاحة: !help, !status, !players, !room"
            result={"command":cmd,"player_id":pid}
        elif cmd=="!status":
            reply=f"البوت يعمل في بيئة SALAYTA التجريبية. اللاعب: {player['nickname']} ({pid})"
            result={"command":cmd,"player_id":pid,"mode":"offline-test"}
        elif cmd=="!players":
            rows=con.execute("SELECT id,nickname,level,status FROM players ORDER BY created_at DESC LIMIT 30").fetchall()
            names=[f"{x['nickname']} [{x['id']}]" for x in rows]
            reply="لاعبو الاختبار: "+("، ".join(names) if names else "لا يوجد")
            result={"command":cmd,"count":len(rows),"players":[dict(x) for x in rows]}
        elif cmd=="!room":
            rows=con.execute("SELECT r.id,r.name,r.capacity,COUNT(m.player_id) AS members FROM rooms r LEFT JOIN room_members m ON m.room_id=r.id GROUP BY r.id ORDER BY r.created_at DESC LIMIT 10").fetchall()
            reply="الغرف التجريبية: "+("؛ ".join(f"{x['name']} ({x['members']}/{x['capacity']})" for x in rows) if rows else "لا توجد غرف")
            result={"command":cmd,"rooms":[dict(x) for x in rows]}
        else:
            reply="أمر غير معروف. اكتب !help"
            result={"command":cmd,"unknown":True}
        event(con,"bot.command",{"player_id":pid,"message":message,"reply":reply})
    return jsonify(ok=True,executed=True,reply=reply,result=result,mode="offline-test")

@app.get("/api/bot/commands")
def bot_commands():
    return jsonify(mode="offline-test",commands=[
        {"command":"!help","description":"عرض الأوامر"},
        {"command":"!status","description":"حالة بوت الاختبار"},
        {"command":"!players","description":"قائمة لاعبي الاختبار"},
        {"command":"!room","description":"معلومات الغرف التجريبية"}
    ])


BOT_PAGE = r"""<!doctype html><html lang="ar" dir="rtl"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>SALAYTA Bot Lab</title>
<style>body{margin:0;padding:18px;background:#0b1324;color:#edf4ff;font-family:system-ui;max-width:850px;margin:auto}.card{background:#142039;border:1px solid #2b3c5b;border-radius:14px;padding:15px;margin:12px 0}input,button,select{width:100%;padding:12px;margin:5px 0;border-radius:9px;border:1px solid #334968;background:#0d182d;color:white;font:inherit}button{background:#125273;cursor:pointer}.row{display:grid;grid-template-columns:1fr 1fr;gap:8px}.chat{height:260px;overflow:auto;background:#08111f;padding:12px;border-radius:10px}.msg{white-space:pre-wrap;background:#172943;padding:10px;border-radius:9px;margin:7px 0}.muted{color:#9aabc3;font-size:12px}@media(max-width:600px){.row{grid-template-columns:1fr}}</style>
<main><h2>SALAYTA — مختبر بوت الشات</h2><p class="muted">بوت أوامر تجريبي يعمل على خادم SALAYTA فقط، وليس داخل Garena.</p>
<section class="card"><input id="token" type="password" placeholder="رمز الإدارة X-SALAYTA-TOKEN"><div class="row"><button onclick="health()">فحص الخدمة</button><button onclick="players()">تحديث اللاعبين</button></div><div id="status" class="muted">أدخل رمز الإدارة ثم حدّث اللاعبين</div></section>
<section class="card"><select id="pid"><option value="">حمّل اللاعبين أولاً</option></select><p class="muted">اختر لاعب اختبار local- من قاعدة SALAYTA.</p><div id="chat" class="chat"></div><div class="row"><input id="msg" placeholder="!help أو !status أو !players أو !room" onkeydown="if(event.key==='Enter')send()"><button onclick="send()">إرسال</button></div><div class="row"><button onclick="quick('!help')">!help</button><button onclick="quick('!status')">!status</button><button onclick="quick('!players')">!players</button><button onclick="quick('!room')">!room</button></div></section></main>
<script>const $=x=>document.getElementById(x);async function api(p,m='GET',b){let h={'Content-Type':'application/json'};if($('token').value)h['X-SALAYTA-TOKEN']=$('token').value;let r=await fetch(p,{method:m,headers:h,body:b?JSON.stringify(b):undefined});let d=await r.json();if(!r.ok)throw Error(d.error||r.status);return d}function say(w,t){let e=document.createElement('div');e.className='msg';e.textContent=w+': '+t;$('chat').appendChild(e);$('chat').scrollTop=$('chat').scrollHeight}async function health(){try{let d=await api('/api/health');$('status').textContent='متصل: '+d.service+' — '+d.mode}catch(e){$('status').textContent=e.message}}async function players(){try{let d=await api('/api/state');$('pid').innerHTML=d.players.map(p=>'<option value="'+p.id+'">'+p.nickname+' — '+p.id+'</option>').join('')||'<option value="">لا يوجد لاعبون</option>';$('status').textContent='تم تحميل '+d.players.length+' لاعب اختبار'}catch(e){$('status').textContent=e.message}}async function send(){let id=$('pid').value,m=$('msg').value.trim();if(!id||!m)return;$('msg').value='';say('أنت',m);try{let d=await api('/api/bot/command','POST',{player_id:id,message:m});say('SALAYTA BOT',d.reply)}catch(e){say('خطأ',e.message)}}function quick(s){$('msg').value=s;send()}health();</script></html>"""
@app.get("/bot")
def bot_console():
    return render_template_string(BOT_PAGE)


# Ensure schema exists under Gunicorn as well as direct Python execution.
init_db()

if __name__=="__main__":
    init_db()
    app.run(host=os.environ.get("SALAYTA_SIM_HOST","127.0.0.1"),port=int(os.environ.get("PORT","5050")),debug=False)
