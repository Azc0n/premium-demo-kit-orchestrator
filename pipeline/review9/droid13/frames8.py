"""Per-frame corrections to native Android captures. Applied before drawing taps."""
import cv2 as cv
import numpy as np
from android_render import Edit as Legacy
import phase8
import edits as v7
from edits import ease, mix, lead, translate

class Frames(Legacy):
    def still(self,i):
        # Use the first frame after the profile card landed. The native
        # preview at 235 still has a one-pixel displacement.
        if self.key=='peer_colors' and i==235:i=239
        return super().still(i)

    def correct_count(self,i,f):
        if self.key!='saved_tags':return f
        import frost8
        return frost8.count(self,i,f)

    def __call__(self,i,f):
        f=phase8.apply(self,i,f)
        if self.key=='animated_userpics':
            import userpics
            import avatar9
            return avatar9.apply(self,i,userpics.apply(self,i,f))
        if self.key=='ai_compose':
            import ai8
            return ai8.apply(self,i,f)
        if self.key=='animated_emoji':
            import emoji8
            return emoji8.apply(self,i,f)
        if self.key=='infinite_reactions':
            import reactions8
            return reactions8.apply(self,i,f)
        if self.key=='voice_to_text':
            import voice8
            return voice8.apply(self,i,f)
        if self.key=='gifts':
            import gifts8,glass8
            return glass8.change_ink(self,i,gifts8.apply(self,i,f))
        if self.key=='emoji_status':
            import status8,glass8
            return glass8.change_ink(self,i,status8.apply(self,i,f))
        if self.key=='saved_tags':
            import frost8
            if 121<=i<=139:return v7.saved_bar(self,frost8.saved_open(self,i),'fixed',i)
            if 213<=i<=224:f=frost8.saved_close(self,i,f)
            layer=v7.polish(self,i,f,Legacy.__call__)
            if 298<=i<=301:layer=frost8.tags(self,i,layer)
            return layer
        if self.key=='business_location':
            import location8
            return location8.apply(self,i,f)
        if self.key=='peer_colors':
            import color8
            return color8.apply(self,i,Legacy.__call__(self,i,f))
        if self.key in ('away_message','greeting_message'):
            import reply8
            return reply8.apply(self,i,f)
        if self.key=='business_hours':
            import hours8
            return hours8.apply(self,i,f)
        return f
