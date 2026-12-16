"""Android display tokens, applied after the scene-specific profile edits."""
import json
from pathlib import Path

LOOKS = {
    'away_message': dict(glassBlurDp=18, control='#8085F4', bubble='#666DF1',
                         outgoingTime='#B8BCFF', incomingTime='#809394', messageTime='9:41'),
    'greeting_message': dict(glassBlurDp=18, control='#1989EA', bubble='#E0FFC7',
                             outgoingTime='#409445', incomingTime='#86868B', messageTime='9:41'),
    'ai_compose': dict(glassBlurDp=18, hideStickerTime=True, control='#4E77E5', link='#416BC9', quote='#416BC9',
                       bubble='#FCFFDC', outgoingTime='#909127', incomingTime='#7C7C7C', messageTime='9:41 PM'),
    'saved_tags': dict(glassBlurDp=18),
    'infinite_reactions': dict(glassBlurDp=18, hideStickerTime=False),
    'animated_userpics': dict(glassBlurDp=18, hideStickerTime=True, control='#ED62A8', link='#AD5A86',
                             bubble='#F6F0D4', outgoingTime='#AC9377', incomingTime='#A09BA0', messageTime='10:30'),
    'animated_emoji': dict(glassBlurDp=18, hideStickerTime=True, control='#9553D3', link='#8752BF', quote='#8752BF',
                            bubble='#F9E7F3', incomingTime='#96959C', messageTime='10:30'),
    'voice_to_text': dict(glassBlurDp=18, hideStickerTime=True, control='#AA78DF', link='#8452B7', quote='#8452B7',
                          bubble='#F9E7F3', incomingTime='#96959C', messageTime='10:30'),
}


def apply(feature, profile, script=None):
    if feature not in LOOKS:
        return
    profile['demoLook'] = LOOKS[feature].copy()
    if feature in ('infinite_reactions', 'animated_userpics', 'saved_tags'):
        # Each capture explicitly chooses its clock format, even after a 24 h scene.
        profile.setdefault('clock', {})['hourFormat'] = '12'
        return
    if feature == 'ai_compose' and script is not None:
        for beat in script.get('beats', []):
            if beat.get('name') == 'aiBurst':
                # The current composer anchors AI on the left, 28 dp before the first glyph.
                beat['params'].update(sizeDp=56, dxDp=-1.0)
            if beat.get('name') == 'playSticker' and script.get('frames') == 720:
                # Five 144-frame frog cycles and four 180-frame emoji cycles share the loop seam.
                beat['params']['rate'] = 720 / 719
    if feature in ('away_message','greeting_message'):
        profile['clock']['time'] = '9:41 PM' if feature=='away_message' else '9:41 AM'
        return
    day = feature != 'ai_compose'
    clock = '10:30 AM' if day else '9:41 PM'
    profile.setdefault('clock', {}).update(time=clock, hourFormat='24' if day else '12')
    for peer in profile.get('contacts', []):
        for msg in peer.get('messages', []):
            if msg.get('time') in ('10:30 PM', '10:30 AM', '9:41 PM'):
                msg['time'] = clock


if __name__ == '__main__':
    import sys
    for item in sys.argv[1:]:
        path = Path(item)
        profile = json.loads(path.read_text())
        script_path = path.with_name('script.json')
        script = json.loads(script_path.read_text())
        apply(path.parent.name, profile, script)
        script_path.write_text(json.dumps(script, ensure_ascii=False, indent=2) + '\n')
        path.write_text(json.dumps(profile, ensure_ascii=False, indent=2) + '\n')
