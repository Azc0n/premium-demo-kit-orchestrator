"""Use the localized preloaded emoji surface when retracting Android's IME."""
from pathlib import Path
import cv2 as cv
import numpy as np
from deliver import engine

class Picker:
    # Android Review 13, tracked on the first keyboard row. The curve starts
    # at the first tap and has a decelerating tail through the last key.
    shifts=(0,3,30,127,222,303,369,420,458,489,513,531,545,555,562,566,567)
    def __init__(self,folder):
        from run import Source
        capture=Source(folder/'animated_emoji.android.en.cut.mov')
        try:
            self.keys=capture.frame(None,139)[603:].copy()
            # Take the clean picker before the emoji selection, with its
            # localized tab captions and fully resolved TGS artwork.
            self.loaded=capture.frame(None,163)
            for x in range(150,750,96):
                patch=self.loaded[734:834,x-42:x+42].astype('i2')
                if ((patch[:,:,0]-patch[:,:,2])>63).sum()<160:
                    raise ValueError(('unresolved emoji at x',x))
            from emoji_flight import Flights
            self.flights=Flights(folder,capture)
        finally:capture.close()
        self.overlay=engine.Overlay(engine.load_taps(str(folder/'touches.json'),402),engine.RING,780/402,0,780,1170)
        # Slider and navigation bar live in different windows.
        self.home=self.keys[538:550,252:528].copy()
        self.longbar=(self.home.mean(axis=2)<146)
        self.keys[538:550,252:528]=self.keys[528:540,252:528]
    def paint(self,i,frame):
        if not 143<=i<163:return
        dy=self.shifts[min(i-143,len(self.shifts)-1)]
        raw=self.loaded.copy()
        if dy<567:
            raw[603+dy:]=self.keys[:567-dy]
            indicator=raw[1141:1153,252:528]
            indicator[self.longbar]=self.home[self.longbar]
        # The top of the touch comes from the original master. Paint only
        # its continuation below the keyboard boundary, exactly once.
        self.overlay.apply(i,raw)
        frame[603:]=raw[603:]
