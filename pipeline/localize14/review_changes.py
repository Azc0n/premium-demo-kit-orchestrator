"""Local jump list for the current review notes. Frame numbers start at one in the player."""
import json
from pathlib import Path

from scene_spec import EDITION

# One row per observation. The language and frames belong to the original note.
NOTES = json.loads(Path(__file__).with_name('review_notes.json').read_text())


def generate(state):
    payload = {key: state[key] for key in ('names', 'features', 'versions', 'previous', 'complete')}
    payload['notes'] = NOTES
    page = PAGE.replace('__EDITION__', str(EDITION)).replace('__PREVIOUS__', str(EDITION-1))
    return page.replace('__NOTES__', json.dumps(payload, ensure_ascii=False).replace('<', r'\u003c'))


PAGE = '''<!doctype html><html lang="ru"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Telegram Premium · Правки Review __EDITION__</title>
<style>
*{box-sizing:border-box}body{font:16px/1.42 -apple-system,BlinkMacSystemFont,system-ui,sans-serif;background:#101217;color:#f6f7fc;max-width:1100px;margin:auto;padding:26px 28px 60px}
nav,header,.tools,article,footer{display:flex;align-items:center;gap:14px;flex-wrap:wrap}
nav,header,footer{justify-content:space-between}a{color:#86caff;text-decoration:none}a:hover{text-decoration:underline}
h1{font-size:32px;letter-spacing:-.9px;margin:25px 0 5px}p,small,footer{color:#b7bfce}p{margin:4px 0 18px}
.tools{position:sticky;top:0;background:#101217f7;padding:14px 0;border-bottom:1px solid #414755;z-index:1}
select,.jump{padding:9px 12px;border:1px solid #394153;border-radius:10px;background:#20252f;color:inherit;font:inherit}
#list{counter-reset:cue}article{gap:22px;padding:20px 2px;border-bottom:1px solid #2c3039}article div:first-child{flex:1;min-width:min(330px,100%)}
h2{font-size:18px;letter-spacing:-.2px;margin:0 0 5px}h2 span{font-variant-numeric:tabular-nums;color:#a998ff;margin-right:10px}
article p{margin:0;max-width:620px;font-size:15px}article div+div{display:flex;gap:7px;flex-wrap:wrap}
.jump{font-size:15px;min-width:56px;padding:8px 11px;color:#a8d9ff;text-align:center;font-variant-numeric:tabular-nums}.jump:hover{background:#323b52;text-decoration:none}
footer{padding:20px 0}b{color:#ad9dff}#nums{font-variant-numeric:tabular-nums}
@media(max-width:640px){body{padding:14px}h1{font-size:26px}article{gap:12px}.tools{gap:6px}select{max-width:100%;font-size:14px}}
</style>
<nav><a href="index.html">← К роликам</a><b>Telegram Premium · Review __EDITION__</b></nav>
<header><h1>Проверка правок</h1><small id="nums"></small></header>
<p>Здесь собраны замечания к Review __PREVIOUS__. Номер кадра открывает плеер на паузе, стрелки ← и → листают по одному кадру.</p>
<div class="tools"><select id="lang" aria-label="Язык"><option value="">Язык из замечания</option></select>
<select id="mode" aria-label="Сравнение"><option value="pair">iOS и Android рядом</option></select></div>
<main id="list"></main><footer><a href="clips.json">Список файлов и SHA-256</a><span id="state"></span></footer>
<script>
const data=__NOTES__,byId=id=>document.getElementById(id),lang=byId('lang'),mode=byId('mode');
const label={ios:'iOS',android:'Android',both:'iOS и Android'},folder={ios:'iOS',android:'android'};
for(const [id,title] of Object.entries(data.names))lang.add(new Option(title,id));
if(Object.keys(data.previous).length){mode.add(new Option('Было и стало','previous'),0);mode.value='previous'}
mode.add(new Option('С английским','english'));
function draw(){
 const keys=Object.keys(data.versions).filter(k=>!lang.value||k.startsWith(lang.value+'/'));
 const changed=keys.filter(k=>data.previous[k]&&data.previous[k]!==data.versions[k]);
 const n=data.notes.length,tens=n%100,ones=n%10;
 byId('nums').textContent=n+' '+(tens>10&&tens<20?'замечаний':ones===1?'замечание':ones>1&&ones<5?'замечания':'замечаний')+(Object.keys(data.previous).length?' · '+changed.length+' из '+keys.length+' файлов изменены':'');
 byId('state').textContent=data.complete?'Плейлист собран':'Сборка продолжается';
 byId('list').replaceChildren();
 data.features.forEach(([scene,title],idx)=>{
  for(const item of data.notes.filter(n=>n.scene===scene)){
   const code=lang.value||item.lang,systems=item.os==='both'?['ios','android']:[item.os];
   const row=document.createElement('article');
   row.innerHTML='<div><h2><span></span></h2><p></p><small></small></div><div></div>';
   row.querySelector('span').textContent=String(idx+1).padStart(2,'0');
   row.querySelector('h2').append(title);
   row.querySelector('p').textContent=item.note;
   row.querySelector('small').textContent=label[item.os]+' · '+data.names[code]+(item.state?' · '+item.state:'');
   for(const os of mode.value==='pair'?['pair']:systems){
    for(const frame of item.frames){
     const view=os==='pair'?'pair':mode.value==='previous'?os+'-previous':os;
     const a=document.createElement('a');
     a.className='jump';a.href='index.html#'+[code,scene,view,frame].join('/');
     a.textContent=(systems.length>1&&os!=='pair'?label[os]+' ':'')+frame;
     a.title=title+' · '+data.names[code]+' · кадр '+frame;
     a.target='_blank';a.rel='noopener';row.lastChild.append(a);
    }
   }
   byId('list').append(row);
  }
 });
}
lang.onchange=mode.onchange=draw;draw();
</script></html>'''
