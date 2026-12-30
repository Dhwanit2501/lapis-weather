"""Navigation and persistent wallpaper choices; only receives focused input."""
import logging
import travel
from dataclasses import replace
from california import SETTINGS, station_zone
from living_bay import ink_masks
from wallpaper import text_layers
from soundscape import blocked
from weather_preview import CHOICES
from weather_atlas import PAGES, COAST

# Preserve the familiar wrap from Walks back to Beach weather.
ACTIVITY_ORDER=(0,1,2,3,6,4,5)

LOG=logging.getLogger('bay-weather')


class Controls:
    def __init__(self,state,count,now):
        self.state=state
        self.options=state.options
        self.count=count
        self.page=None
        self.selected=self.mode=self.cursor=0
        self.last_touch=now
        self.pressed=None
        self.tick=self.override=None
        self.smart_key=self.smart_pick=None
        self.direction=1
        self.activity=0
        self.section=self.offset=0
        self.draft=None
        self.row=0
        self.save_error=False
        self.ready=self.lifted=False
        self.shift=self.lens=(0,0)
        self.put_down=None
        self.manual_view=False
        self.gallery_mode='California'
        self.deck=()
        self.view=None
        self.tap_due=None
        self.toast=None
        self.toast_end=0.
        self.wipe=self.reel=None
        self.swiped=False

    def notice(self,message,now):
        self.toast,self.toast_end=message,now+1.5

    def input(self,code,wall,now,steps=8):
        # Open the forecast immediately. Only a second, uninterrupted tap
        # from the wallpaper may close it and toggle the wallpaper's gain.
        double=(code==9 and self.tap_due is not None and now<=self.tap_due and
                self.page=='forecast' and self.state.demo is None)
        self.tap_due=None
        first=(code==9 and not self.page and self.state.demo is None and self.count==20)
        self.handle(code,wall,now,steps)
        if first and self.page=='forecast':
            self.tap_due=now+.34
        elif double:
            self.options.sound=not self.options.sound
            self.save()
            self.state.revision+=1
            hour=wall.astimezone(station_zone(self.state.station)).hour
            reason=blocked(self.options,hour,self.state.low_power)
            levels=f'Wallpaper {self.options.wallpaper_volume}% · Weather {self.options.weather_volume}%'
            message=(reason or levels) if self.options.sound else 'Sound off'
            self.notice(message,now)

    def schedule(self,wall):
        deck=travel.deck(self.state) if self.count==20 else ()
        if deck:
            # Keep California favorites and their ordering independent.
            tick,base=self.options.scheduled(wall,len(deck),favorites=False)
        else:
            tick,base=self.options.scheduled(wall,self.count)
        if tick!=self.tick or deck!=self.deck:
            self.tick,self.override=tick,None
            self.deck=deck
        if self.count==20 and self.options.smart_rotation:
            o=self.options
            location=self.state.station if o.weather_mode=='Auto IP' else None
            key=(tick,deck,o.interval,o.weather_mode,location,o.favorites_only,o.favorites,o.shuffle)
            # Lock to one decision per interval. In Landscape mode a selection
            # changes the station; reacting again would cause a feedback loop.
            if key!=self.smart_key:
                weather=self.state.live(wall)
                if weather:
                    from scene_choice import choose
                    self.smart_pick=choose(o,deck,weather,wall,tick,base,self.smart_pick)
                    self.smart_key=key
            if self.smart_key==key:
                base=self.smart_pick
        else:
            self.smart_key=self.smart_pick=None
        pos=base if self.override is None else self.override
        self.view=deck[pos] if deck else None
        return pos

    def open_gallery(self,showing):
        self.gallery_mode=self.options.collection if self.deck else 'California'
        self.page,self.cursor='gallery',showing

    def gallery_deck(self):
        deck=travel.deck(self.state,self.gallery_mode)
        if not deck:
            self.gallery_mode='California'
        self.cursor%=len(deck) or self.count
        return deck

    def save(self):
        try:
            self.options.save()
        except OSError as exc:
            LOG.warning('Cannot persist wallpaper settings: %s',exc)

    def reset(self,now):
        self.tap_due=self.toast=None
        self.page=self.pressed=None
        self.reel=self.wipe=None
        self.swiped=False
        self.last_touch=now

    def motion(self,active,shift,now):
        self.ready=True
        if active!=self.lifted:
            self.manual_view=False
        if self.lifted and not active:
            self.put_down=now
        self.lifted=active
        # Retain the sensor's tenths for long panoramic travel. Rounding here
        # would turn the outermost part of the pan into seven-pixel steps.
        self.lens=tuple(shift) if active and self.options.tilt else (0,0)
        self.shift=tuple(round(v) for v in self.lens)

    def stop_motion(self,now):
        self.ready=self.lifted=False
        self.shift=self.lens=(0,0)
        self.put_down=None
        self.last_touch=now

    def fade(self,now):
        auto=self.ready and self.options.glance
        if self.page or self.state.demo is not None or self.mode!=0 or self.lifted:
            return 0
        if not self.options.immersive and not auto:
            return 0
        start=self.last_touch+30
        if auto and self.put_down is not None and self.put_down>self.last_touch:
            start=self.put_down+3
        return min(30,max(0,int((now-start)*30)))

    def handle(self,code,wall,now,steps=8):
        state=self.state
        showing=self.schedule(wall)
        if code==1:
            self.swiped=False
            self.pressed=now
            return
        if code==3:
            return
        if self.page=='replay':
            if code in (2,4,9,10):
                self.reset(now)
            return
        if self.swiped and code==2:
            self.swiped=False
            self.pressed=None
            return
        if (self.pressed is not None and code in (7,8) and not self.page and self.count==20
                and self.options.glass and (self.options.effects or state.demo is not None)):
            self.wipe=(now,1 if code==8 else -1)
            self.swiped=True
            self.last_touch=now
            return
        held=code==2 and self.pressed is not None and now-self.pressed>=.65
        self.pressed=None
        was_hidden=self.fade(now)>0
        self.last_touch=now
        if was_hidden and self.options.immersive and code in (4,9,10):
            return
        if state.demo is not None:
            steps=state.step_count
            if code in (4,9,10):
                state.preview_step(steps,now)
            elif code in (2,7,8):
                state.preview_step((state.demo+(-1 if code==8 else 1))%steps,now)
            return
        if code==9:
            if self.page=='edit_trip':
                self.page='trip'
                self.draft=None
            else:
                self.page=None if self.page else 'forecast'
        elif self.page=='preview':
            if code in (2,4):
                self.page=None
                state.single_preview=True
                state.preview_step(self.cursor,now)
            elif code in (5,6,7,8):
                self.cursor=(self.cursor+{5:-2,6:2,7:1,8:-1}[code])%len(CHOICES)
        elif self.page=='atlas':
            if code in (2,4):
                self.page='detail'
                self.offset=0
            elif code in (5,6,7,8):
                self.section=(self.section+{5:-2,6:2,7:1,8:-1}[code])%len(PAGES)
        elif self.page=='detail':
            if code in (2,4):
                self.page='atlas'
            elif code in (7,8):
                self.section=(self.section+(1 if code==7 else -1))%len(PAGES)
                self.offset=0
            elif code in (5,6) and PAGES[self.section] in ('marine','terrain'):
                sites=len(COAST) if PAGES[self.section]=='marine' else 20
                self.offset=(self.offset+(1 if code==6 else -1))%sites
        elif self.page=='golden':
            if code in (7,8):
                i=ACTIVITY_ORDER.index(self.activity)+(1 if code==7 else -1)
                self.activity=ACTIVITY_ORDER[i%len(ACTIVITY_ORDER)]
            elif code in (2,6):
                self.page='trip'
            elif code==5:
                self.page='forecast'
        elif self.page=='trip':
            if code==5:
                self.page='golden'
            elif code==2:
                self.page='edit_trip'
                self.row=0
                self.save_error=False
                plan=state.plan
                self.draft=replace(plan,once='',rule=plan.rule if plan.next_trip(wall) else 1)
        elif self.page=='edit_trip':
            if code in (5,6):
                self.row=(self.row+(1 if code==6 else -1))%6
            elif code in (7,8):
                self.draft=self.draft.edit(self.row,1 if code==7 else -1)
            elif code==2:
                plan=self.draft.committed(wall)
                try:
                    plan.save()
                except OSError as exc:
                    LOG.warning('Cannot persist departure: %s',exc)
                    self.save_error=True
                    return
                state.plan=plan
                state.trip_refresh.set()
                state.revision+=1
                self.draft=None
                self.page='trip'
        elif self.page=='gallery':
            deck=self.gallery_deck()
            if code==6:
                modes=travel.available(state)
                self.gallery_mode=modes[(modes.index(self.gallery_mode)+1)%len(modes)]
                self.cursor=0
            elif code in (7,8):
                self.cursor=(self.cursor+(1 if code==7 else -1))%(len(deck) or self.count)
            elif code==5 and not deck:
                self.options.star(self.cursor)
                self.save()
            elif code==2:
                if self.gallery_mode!=self.options.collection and (deck or self.deck):
                    self.options.collection=self.gallery_mode
                    self.save()
                    self.schedule(wall)
                    state.revision+=1
                self.override=self.cursor
                self.page=None
        elif self.page in ('forecast','week','alerts'):
            if code==4 or held:
                self.page='atlas'
                self.offset=0
            elif code==2:
                self.page,self.selected='settings',0
            elif code==6:
                self.page='golden'
            elif code==5 and self.count==20:
                self.open_gallery(showing)
            elif code in (7,8):
                data=state.outlook(wall)
                pages=['forecast','week']
                if getattr(data,'alerts',()):
                    pages.append('alerts')
                cur=pages.index(self.page) if self.page in pages else 0
                self.page=pages[(cur+(1 if code==7 else -1))%len(pages)]
        elif self.page=='settings':
            if held and self.count==20:
                self.selected=0 if 28<=self.selected<37 else 28
            elif code==4 and SETTINGS[self.selected][0]=='day_replay' and self.count==20:
                if not self.options.day_replay:
                    self.notice('Enable Daily replay first',now)
                else:
                    state.record(wall)
                    self.reel=state.journal.start(now,0 if self.view else showing,self.view)
                    if not self.reel:
                        self.notice('Waiting for two readings',now)
                    else:
                        self.page='replay'
                        self.toast=None
            elif code==4 and 28<=self.selected<37 and self.count==20:
                reason=blocked(self.options,wall.astimezone(station_zone(state.station)).hour,state.low_power)
                if reason:
                    self.notice('Enable sound first' if reason=='Sound off' else reason,now)
                else:
                    self.page=None
                    self.toast=None
                    state.sound_preview=True
                    state.preview_step(0,now)
            elif code in (5,6):
                self.selected=(self.selected+(1 if code==6 else -1))%len(SETTINGS)
            elif code in (2,7,8):
                self.options.toggle(self.selected,-1 if code==8 else 1)
                self.save()
                key=SETTINGS[self.selected][0]
                if 28<=self.selected<37:
                    self.toast=None
                if key in ('interval','favorites_only','shuffle','collection','smart_rotation'):
                    self.override=None
                state.revision+=1
                if key in ('celsius','clock24'):
                    text_layers.cache_clear()
                    ink_masks.cache_clear()
                if key=='day_replay':
                    self.toast=None
                    state.record(wall)
                if key=='weather_mode':
                    state.locator.reset()
                    state.select_station(0 if self.view else showing)
                if key in ('weather_mode','mountain'):
                    state.refresh.set()
                    state.extras_refresh.set()
                    state.trip_refresh.set()
        elif held and self.count==20:
            self.open_gallery(showing)
        elif code==4:
            if self.count==20:
                self.page='preview'
                self.cursor=0
                self.toast=None
            else:
                state.preview_step(0,now)
        elif code in (5,6):
            if self.lifted and not self.manual_view:
                self.mode=0
                self.manual_view=True
            self.mode=(self.mode+(1 if code==5 else -1))%3
        elif code==10:
            self.override=None
        elif code in (2,7,8):
            self.direction=-1 if code==8 else 1
            self.override=(showing+self.direction)%(len(self.deck) or self.count)
