"""Local jump list for the Review 16 notes. Frame numbers start at one in the player."""
import json

# The initial language and frame belong to the original observation.
CUES = {
    'infinite_reactions': ('en', 'Вторую реакцию выбирают из набора Robo Emoji. Проверьте загрузку рядов и переход от нажатия к полёту.', [135, 651, 692, 730, 795]),
    'animated_userpics': ('en', 'На iOS следите за перелётом аватара и нижним краем острова при выходе из историй.', [123, 153, 159, 289, 451, 472]),
    'effects': ('ru', 'На Android все ряды появляются при раскрытии. Проверьте замедление прокрутки и размытие чата под статусом.', [277, 286, 318, 394, 450, 502, 617, 991]),
    'profile_badge': ('ru', 'В русской версии в списке и шапке целиком видно «Премиальный пользователь».', [27, 81, 150]),
    'more_upload': ('ru', 'На iOS проверьте стекло возле отправки, строки под Presets.zip и поле ввода при возврате к началу.', [1, 267, 272, 283, 351, 361, 378]),
    'quick_replies': ('ru', 'Команды после косой черты остаются английскими. Описания и отправляемые ответы переводятся.', [95, 215, 300]),
    'last_seen': ('ru', 'Под переключателем видно пояснение. При открытии профиля на iOS следите за именем.', [415, 573]),
    'wallpapers': ('ru', 'По очереди показываем две темы и открываем галерею. После установки фото в чате под стикером LOL появляется подтверждение, а под ним — ответ с сердцем.', [226, 286, 346, 406, 478, 752, 844, 903]),
    'saved_tags': ('ru', 'В списке чатов на обеих платформах указан 2027 год. В меню меток зелёная галочка реагирует на нажатие.', [1, 36, 151, 183, 202]),
    'peer_colors': ('ru', 'Белое кольцо следует центру каждого выбранного цвета в палитрах имени и профиля.', [98, 183, 276, 350]),
    'gifts': ('ru', 'На iOS проверьте появление кнопки улучшения, смену страницы и строки характеристик во время конфетти. Затем видны вкладки с подарками и углы профиля.', [146, 153, 171, 191, 425, 428, 508, 607, 649, 1127]),
    'emoji_status': ('ru', 'При переходе на светлый экран iOS проверьте нижний край острова и заливку батареи.', [1, 16, 1119, 1121, 1143]),
    'animated_emoji': ('ru', 'На Android видны оба перелёта до курсора. На iOS с кадра 406 панель эмодзи уходит вместе с полем ввода и уступает место клавиатуре.', [182, 191, 294, 303, 406, 417, 421, 424, 431, 441]),
    'business_links': ('ru', 'На iOS виден переход между страницами. На Android проследите за фоном плашки с датой, пока в чате появляются сообщения.', [75, 94, 109, 193, 211, 219, 440, 469, 491]),
    'message_privacy': ('ru', 'На Android проверьте обе плашки оплаты, фон внутри цифр и появление повторного платежа.', [129, 274, 694, 776, 835, 843, 919]),
    'pm_noforwards': ('ru', 'На Android проверьте размытие системного сообщения и левый угол светлой рамки заблокированного снимка.', [325, 380, 653, 681, 723]),
    'todo': ('ru', 'На Android проверьте фон уведомлений об отметках в списке.', [482, 490]),
    'no_ads': ('ru', 'На iOS подпись под видео должна оставаться чёткой у кнопки отключения звука в начале и в конце прокрутки.', [4, 15, 27, 33, 42, 271, 278]),
    'advanced_chat_management': ('ru', 'При перемещении папки на Android следите за её положением в момент отпускания.', [154, 181, 218]),
    'faster_download': ('ru', 'На iOS при прокрутке над архивом остаётся видно видео. Проверьте область под шапкой.', [245, 256, 273]),
    'translations': ('ru', 'При смене языка следите за положением верхнего сообщения и за переходом между двумя переводами.', [140, 345, 464, 490]),
}


def generate(state):
    payload = {key: state[key] for key in ('names', 'features', 'versions', 'previous', 'complete')}
    payload['cues'] = CUES
    return PAGE.replace('__CUES__', json.dumps(payload, ensure_ascii=False).replace('<', r'\u003c'))


PAGE = '''<!doctype html><html lang="ru"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Telegram Premium · Правки Review 16</title>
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
<nav><a href="index.html">← К роликам</a><b>Telegram Premium · Review 16</b></nav>
<header><h1>Проверка правок</h1><small id="nums"></small></header>
<p>Выберите язык и режим сравнения. Номер кадра открывает проигрыватель на паузе. Для покадрового просмотра используйте стрелки ← и →.</p>
<div class="tools"><select id="lang" aria-label="Язык"><option value="">Язык из замечания</option></select>
<select id="mode" aria-label="Сравнение"><option value="pair">iOS и Android</option><option value="ios">iOS с английским</option><option value="android">Android с английским</option></select></div>
<main id="list"></main><footer><a href="clips.json">Список файлов и SHA-256</a><span id="state"></span></footer>
<script>
const data=__CUES__,byId=id=>document.getElementById(id),lang=byId('lang'),mode=byId('mode');
for(const [id,title] of Object.entries(data.names))lang.add(new Option(title,id));
if(Object.keys(data.previous).length){
 for(const name of ['iOS','Android'])mode.add(new Option(name+' с Review 15',name.toLowerCase()+'15'));
}
function draw(){
 const keys=Object.keys(data.versions).filter(k=>!lang.value||k.startsWith(lang.value+'/'));
 const changes=keys.filter(k=>data.previous[k]&&data.previous[k]!==data.versions[k]);
 byId('nums').textContent=Object.keys(data.cues).length+' сцен'+(Object.keys(data.previous).length?' · '+changes.length+' из '+keys.length+' файлов изменены':'');
 byId('state').textContent=data.complete?'Плейлист собран':'Сборка продолжается';
 byId('list').replaceChildren();
 data.features.forEach(([scene,title],idx)=>{
   if(!data.cues[scene])return;
   const [src,note,frames]=data.cues[scene],code=lang.value||src;
   const row=document.createElement('article');
   row.innerHTML='<div><h2><span></span></h2><p></p><small></small></div><div></div>';
   row.querySelector('span').textContent=String(idx+1).padStart(2,'0');
   row.querySelector('h2').append(title);
   row.querySelector('p').textContent=note;
   const touched=['iOS','android'].filter(os=>changes.includes(code+'/'+os+'/'+scene));
   row.querySelector('small').textContent=data.names[code]+(touched.length?' · '+touched.join(' + ').replace('android','Android'):'');
   for(const frame of frames){
     const a=document.createElement('a');
     a.className='jump';a.href='index.html#'+[code,scene,mode.value,frame].join('/');
     a.textContent=frame;a.title=title+' · '+data.names[code]+' · кадр '+frame;
     a.target='_blank';a.rel='noopener';row.lastChild.append(a);
   }
   byId('list').append(row);
 });
}
lang.onchange=mode.onchange=draw;draw();
</script></html>'''
