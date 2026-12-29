"""Questie's private host contract, exercised against the plugin in Lua 5.1."""
from pathlib import Path

import pytest
from lupa.lua51 import LuaRuntime

ROOT = Path(__file__).resolve().parents[1]

# Reusable without the Connect double below. The caller supplies WoW globals.
HOST_LUA = """
Q = {}
local function frame(parent, top, height)
    local f = {parent=parent, top=top, height=height, level=3, scale=1, hooks={}}
    function f:GetParent() return self.parent end
    function f:GetTop() return self.top end
    function f:GetBottom() return self.top and self.top - self.height end
    function f:GetHeight() return self.height end
    function f:GetLeft() return self.left end
    function f:GetCenter() return self.left + self.height/2, self.centerY end
    function f:GetFrameStrata() return self.strata or "MEDIUM" end
    function f:GetFrameLevel() return self.level end
    function f:GetEffectiveScale() return self.scale end
    function f:IsVisible() return not self.hidden end
    function f:HookScript(name, cb)
        local list = self.hooks[name] or {}
        self.hooks[name] = list
        list[#list+1] = cb
    end
    function f:Fire(name, ...)
        for _, fn in ipairs(self.hooks[name] or {}) do fn(self, ...) end
    end
    function f:Hide() self.hidden=true; self:Fire("OnHide") end
    function f:Show() self.hidden=false; self:Fire("OnShow") end
    function f:SetPoint() end
    function f:SetScale(scale) self.scale=scale end
    return f
end
function Q.add(index, id, y)
    local line = frame(Q.child, y+7, 16)
    local anchor = frame(line, y+8, 16)
    anchor.left, anchor.centerY, anchor.level = 120, y, 100
    line.mode, line.expandQuest = "quest", anchor
    function line:SetQuest(quest) self.Quest=quest; self.expandQuest.questId=quest.Id end
    function line:SetMode(mode) self.mode=mode end
    line:SetQuest({Id=id})
    Q.lines[index] = line
    return line
end
function Q.install(id)
    Questie = {db={profile={trackerEnabled=true}}}
    Q.base = frame(UIParent,420,140)
    function Q.base:StartMoving() end
    function Q.base:StartSizing() end
    function Q.base:StopMovingOrSizing() end
    Q.view = frame(Q.base,400,100)
    Q.view.offset = 0
    Q.child = frame(Q.view,400,800)
    Q.view.child = Q.child
    function Q.view:GetScrollChild() return self.child end
    function Q.view:GetVerticalScroll() return self.offset end
    function Q.view:SetScrollChild(child) self.child=child end
    Questie_BaseFrame = Q.base
    TrackedQuestsScrollFrame, TrackedQuestsScrollChildFrame = Q.view, Q.child
    Q.lines, Q.reads = {}, 0
    Q.line = Q.add(1,id,350)
    Q.anchor = Q.line.expandQuest
    local lines = Q.lines
    Q.pool = {
        GetLine=function(i) Q.reads=Q.reads+1; return lines[i] end,
        GetHighestIndex=function() return #lines end,
        ResetLinesForChange=function() for i=#lines,1,-1 do lines[i]=nil end end,
        HideUnusedLines=function() end,
        RefreshHighlight=function() end,
    }
    Q.tracker = {Update=function() end, UpdateFormatting=function() end}
    QuestieLoader = {ImportModule=function(_,name)
        if name=="TrackerLinePool" then return Q.pool end
        if name=="QuestieTracker" then return Q.tracker end
    end}
end
"""

CLIENT_LUA = """
private, frames, timers, calls, hooks = {}, {}, {}, 0, 0
UIParent = {scale=1, GetHeight=function() return 1080 end,
            GetEffectiveScale=function(self) return self.scale end}
function InCombatLockdown() return combat end
function IsMouseButtonDown() return held end
SECRET = {}
function issecretvalue(value) return value==SECRET end
function hooksecurefunc(obj, name, fn)
    local original = assert(obj[name])
    hooks=hooks+1
    obj[name] = function(...)
        local result = {original(...)}
        fn(...)
        return unpack(result)
    end
end
C_Timer = {After=function(_,fn) timers[#timers+1]=fn end}
function flush()
    local pending = timers
    timers = {}
    for _, fn in ipairs(pending) do fn() end
end
function CreateFrame(kind,name,parent,template)
    assert(kind=="Frame" and name==nil and template==nil)
    local f={events={}}
    function f:RegisterEvent(event) self.events[event]=true end
    function f:UnregisterEvent(event) self.events[event]=nil end
    function f:UnregisterAllEvents() self.events={} end
    function f:GetScript(name) return self[name] end
    function f:SetScript(name,fn) self[name]=fn end
    frames[#frames+1]=f
    return f
end
function step()
    for _, f in ipairs(frames) do if f.OnUpdate then f:OnUpdate(1/60) end end
end
function event(name)
    for _, f in ipairs(frames) do if f.events[name] then f:OnEvent(name) end end
end
function sync()
    calls=calls+1
    rows=adapter.GetRows()
    return true
end
function start()
    assert(adapter.IsAvailable())
    local ctx = {SyncRows=sync, GetSettings=function() return {offset=offset or 35} end}
    assert(adapter.OnEnable(ctx)~=false)
    sync()
end
NextConnectAPI = {apiMajor=1,RegisterPlugin=function(m,a)
    assert(not meta)
    meta,adapter=m,a
    return {}
end}
"""


def load_plugin(lua):
    for name in ("Tracker.lua", "Plugin.lua"):
        path = ROOT / name
        assert path.is_file(), f"Missing plugin file {name}"
        lua.execute('assert(loadstring(...))("NextQuestie",private)', path.read_text(), name)


@pytest.fixture
def client():
    lua = LuaRuntime(unpack_returned_tuples=True)
    lua.execute(CLIENT_LUA)
    lua.execute(HOST_LUA)
    return lua


def test_registration_is_inert_and_declares_only_the_forever_overlay(client):
    client.execute("""
        setmetatable(_G,{__index=function(_, key)
            assert(key~="Questie" and key~="QuestieLoader" and key~="Questie_BaseFrame")
        end})
    """)
    load_plugin(client)
    client.execute("""
        assert(meta.id=="jacknine.next.questie" and meta.logicalSourceId=="tracker:questie")
        assert(meta.apiMajor==1 and meta.minApiMinor==0 and meta.version=="1.0.0")
        assert(meta.title=="Questie" and #meta.upstream==1 and meta.upstream[1]=="Questie")
        assert(table.concat(meta.interfaces, ", ") == "16001, 11509, 20506, 50504")
        assert(#meta.capabilities==1 and meta.capabilities[1]=="trackerOverlay")
        local s=meta.settings.offset
        assert(s.scope=="account" and s.kind=="integer" and s.default==35 and s.min==-240 and s.max==240)
        assert(#frames==0 and #timers==0 and hooks==0)
    """)


@pytest.mark.parametrize("api", ["nil", "{apiMajor=2,RegisterPlugin=error}"])
def test_missing_or_incompatible_connect_is_quiet(client, api):
    client.execute(f"NextConnectAPI={api}")
    load_plugin(client)
    client.execute("assert(not meta and #frames==0 and #timers==0)")


def test_publishes_centered_quest_geometry_from_account_offset(client):
    load_plugin(client)
    client.execute("""
        Q.install(42)
        start()
        local r=assert(rows[1])
        assert(#rows==1 and type(r.rowId)=="string" and r.questID==42)
        assert(r.x==76 and r.y==350 and r.size==16 and r.strata=="MEDIUM" and r.level==100)
        assert(adapter.IsCurrent(r.rowId,42) and not adapter.IsCurrent(r.rowId,41))
        offset=0
        assert(not adapter.IsCurrent(r.rowId,42))
        sync()
        assert(rows[1].x==111)
        UIParent.scale=0.8
        offset=-12
        sync()
        assert(rows[1].x==153.75 and rows[1].size==20 and rows[1].y==437.5)
    """)


@pytest.fixture
def tracker(client):
    load_plugin(client)
    client.execute("Q.install(42); start()")
    return client


def test_scan_and_output_are_bounded_and_only_quest_titles_are_sent(tracker):
    tracker.execute("""
        for i=2,251 do Q.add(i, i+100, 350) end
        Q.pool.GetHighestIndex=function() return 100000000 end
        for i=1,249 do Q.lines[i].mode="objective" end
        Q.reads=0
        sync()
        assert(Q.reads==250 and #rows==1 and rows[1].questID==350)
        for i=1,250 do Q.lines[i].mode="quest" end
        Q.reads=0
        sync()
        assert(#rows==32 and Q.reads==32)
        local unique={}
        for _,r in ipairs(rows) do
            assert(not unique[r.rowId])
            unique[r.rowId]=true
            for _, value in pairs(r) do assert(type(value)=="number" or type(value)=="string") end
        end
        Q.pool.GetHighestIndex=function() return 0/0 end
        sync()
        assert(#rows==0)
    """)


def test_one_pixel_title_inset_scaled_screen_and_clipped_edges(tracker):
    tracker.execute("""
        local a=Q.anchor
        local b=Q.add(2, 43, 307.99).expandQuest
        a.centerY, Q.line.top=393, 400
        sync()
        assert(#rows==1 and rows[1].questID==42 and rows[1].y==392)
        Q.line.top=400.01
        b.centerY=307.9999
        sync()
        assert(#rows==1 and rows[1].questID==43)
        Q.base.scale, Q.base.top, Q.base.height=0.5, 800, 170
        sync()
        assert(#rows==0)
        b.centerY=323
        sync()
        assert(#rows==1 and rows[1].questID==43)
        function UIParent:GetHeight() return 330 end
        sync()
        assert(#rows==0)
    """)


def test_effective_scale_and_child_adjustment_use_independent_units(tracker):
    tracker.execute("""
        UIParent.scale=0.8
        Q.view.scale=0.8
        Q.child.scale=0.4
        Q.child.top=800
        Q.base.scale=0.8
        Q.anchor.centerY=280
        Q.view.offset=10
        sync()
        assert(rows[1].x==95 and rows[1].y==360 and rows[1].size==20)
        Q.child.top=820
        Q.anchor.centerY=288
        sync()
        assert(rows[1].y==360)
    """)


@pytest.mark.parametrize("change", [
    "Q.line.mode='objective'", "Q.line.Quest={Id=0}", "Q.line.Quest={Id=42.5}",
    "Q.line.Quest={Id=SECRET}", "Q.line.Quest=false", "Q.line.expandQuest=nil",
    "Q.anchor.hidden=true", "Q.line.hidden=true", "Q.child.hidden=true",
    "Q.base.hidden=true", "Q.view.hidden=true", "Q.line.parent=UIParent",
    "Q.view.child=nil", "Q.line.parent={}", "Questie_BaseFrame={}",
    "Q.base.top=nil", "Q.anchor.centerY=nil", "Q.anchor.left=0/0",
    "Q.line.level=SECRET", "Q.anchor.level=10001", "Q.line.strata='TOOLTIP'",
    "Q.view.offset=math.huge", "Q.child.scale=0", "UIParent.scale=0",
    "Q.anchor.height=7", "Q.anchor.height=65", "Q.anchor.left=70000",
    "Questie.db.profile.trackerEnabled=false", "QuestieLoader=nil",
    "Q.pool.GetHighestIndex=function() return 0 end",
])
def test_bad_row_or_detached_host_expires_immediately(tracker, change):
    tracker.execute(f"""
        local id=rows[1].rowId
        {change}
        assert(adapter.IsCurrent(id,42)==false)
        sync()
        assert(#rows==0 and not adapter.IsCurrent(id,42))
    """)


def test_validation_rechecks_one_slot_and_rejects_replaced_frames(tracker):
    tracker.execute("""
        Q.add(2,43,360)
        sync()
        local id=rows[2].rowId
        Q.reads=0
        assert(adapter.IsCurrent(id,43) and Q.reads==1)
        Q.lines[2].expandQuest.left=120.0001
        assert(adapter.IsCurrent(id,43))
        Q.lines[2].expandQuest.left=120.01
        assert(not adapter.IsCurrent(id,43))
        Q.add(2,43,360)
        assert(not adapter.IsCurrent(id,43))
        sync()
        assert(adapter.IsCurrent(rows[2].rowId,43))
        Q.lines[2].expandQuest=Q.add(3,43,360).expandQuest
        assert(not adapter.IsCurrent(rows[2].rowId,43))
    """)


def test_flat_fallback_never_broadens_detached_scrolling_rows(client):
    load_plugin(client)
    client.execute("""
        Q.install(42)
        local function flat()
            Questie_BaseFrame, TrackedQuestsScrollFrame, TrackedQuestsScrollChildFrame=nil,nil,nil
            Q.line.parent=UIParent
        end
        flat()
        start()
        assert(rows[1].size==22 and rows[1].x==73)
        Q.line.parent=Q.child
        sync()
        assert(rows[1].size==16)
        flat()
        sync()
        assert(#rows==0)
    """)


@pytest.mark.parametrize("delayed", [True, False])
def test_scroll_compensates_only_unapplied_motion_without_a_timer(tracker, delayed):
    tracker.globals().delayed = delayed
    tracker.execute("""
        local b=Q.add(2,43,280).expandQuest
        local function layout(n)
            Q.child.top=400+n
            Q.anchor.centerY=350+n
            b.centerY=280+n
        end
        for _,n in ipairs({50,70.5,50,0,50}) do
            if not delayed then layout(n) end
            -- The callback can also run before GetVerticalScroll catches up.
            Q.view:Fire("OnVerticalScroll",n)
            assert(#rows==1 and rows[1].questID==(n==0 and 42 or 43))
            assert(rows[1].y==(n==0 and 350 or 280+n))
            if delayed then layout(n) end
            Q.view.offset=n
            assert(adapter.IsCurrent(rows[1].rowId, rows[1].questID))
            assert(#timers==0)
        end
    """)


@pytest.mark.parametrize("part", ["base", "view", "child", "line", "anchor"])
def test_hide_clears_and_show_rebinds_in_same_frame(tracker, part):
    tracker.execute(f"""
        local frame=Q.{part}
        local id=rows[1].rowId
        frame:Hide()
        assert(#rows==0 and not adapter.IsCurrent(id,42))
        frame:Show()
        assert(#rows==1 and adapter.IsCurrent(rows[1].rowId,42))
    """)


def test_recycled_row_and_rebuild_in_same_view(tracker):
    tracker.execute("""
        local id=rows[1].rowId
        Q.line:SetQuest({Id=43})
        assert(rows[1].questID==43 and not adapter.IsCurrent(id,42))
        Q.line:SetMode("objective")
        assert(#rows==0)
        Q.line:SetMode("quest")
        assert(rows[1].questID==43)
        Q.pool.ResetLinesForChange()
        assert(#rows==0)
        local nextLine=Q.add(1,44,330)
        Q.pool.HideUnusedLines()
        assert(rows[1].questID==44)
        local before=calls
        Q.line:Hide()
        assert(calls==before and rows[1].questID==44)
        nextLine.Quest,nextLine.expandQuest.questId={Id=45},45
        Q.tracker:UpdateFormatting()
        assert(rows[1].questID==45)
        nextLine.Quest,nextLine.expandQuest.questId={Id=46},46
        Q.tracker:Update()
        assert(rows[1].questID==46)
    """)


def test_layout_burst_remeasures_once_after_last_callback(tracker):
    tracker.execute("""
        for i=1,10 do
            Q.anchor.centerY=350+i
            Q.view:Fire("OnSizeChanged",250,100-i)
            assert(rows[1].y==350+i)
        end
        assert(#timers==1)
        Q.anchor.centerY=365
        flush()
        assert(rows[1].y==365 and #timers==0)
        Q.base.height=60
        Q.base:Fire("OnSizeChanged",250,60)
        assert(#rows==0)
        Q.base.height=140
        Q.base:Fire("OnSizeChanged",250,140)
        assert(rows[1].y==365)
        Q.view:SetScrollChild(nil)
        assert(#rows==0)
        Q.view:SetScrollChild(Q.child)
        assert(rows[1].y==365)
    """)


def test_scale_point_and_font_changes_reposition_before_any_timer(tracker):
    tracker.execute("""
        Q.anchor.centerY=280
        Q.anchor:SetScale(1.25)
        assert(rows[1].size==20 and rows[1].x==95 and rows[1].y==350)
        Q.anchor.height=20
        Q.anchor:Fire("OnSizeChanged",20,20)
        assert(rows[1].size==25 and rows[1].x==92.5)
        Q.anchor.left=130
        Q.base:SetPoint()
        assert(rows[1].x==105)
        UIParent.scale=0.5
        event("UI_SCALE_CHANGED")
        assert(rows[1].x==210 and rows[1].y==700)
        Q.base.top=350
        Q.base:SetScale(0.75)
        assert(#rows==0)
    """)


def test_replaced_host_and_its_pending_layout_are_inert(tracker):
    tracker.execute("""
        local oldView,oldPool,oldTracker=Q.view,Q.pool,Q.tracker
        oldView:Fire("OnSizeChanged")
        assert(#timers==1)
        Q.install(43)
        sync()
        local before=calls
        oldView:Fire("OnVerticalScroll",10)
        oldPool.ResetLinesForChange()
        oldTracker:Update()
        flush()
        assert(calls==before and rows[1].questID==43)
        Q.view:Fire("OnVerticalScroll",10)
        assert(calls==before+1 and rows[1].y==360)
    """)


def test_observers_are_reused_but_pending_work_dies_with_its_context(tracker):
    tracker.execute("""
        local installed,allocated=hooks,#frames
        for i=1,5 do
            Q.view:Fire("OnSizeChanged")
            assert(#timers==1)
            adapter.OnDisable()
            local before=calls
            Q.view:Fire("OnVerticalScroll",0)
            Q.line:SetQuest({Id=50+i})
            Q.tracker:Update()
            event("UI_SCALE_CHANGED")
            assert(calls==before and #adapter.GetRows()==0)
            start()
            assert(calls==before+1 and rows[1].questID==50+i)
            flush()
            assert(calls==before+1)
            Q.view:Fire("OnVerticalScroll",10)
            assert(calls==before+2 and rows[1].y==360)
            assert(hooks==installed and #frames==allocated)
            assert(#Q.view.hooks.OnVerticalScroll==1 and #Q.anchor.hooks.OnHide==1)
        end
    """)


def test_movement_tracks_every_position_and_settles_without_polling(tracker):
    tracker.execute("""
        local before=Q.reads
        step(); step()
        assert(Q.reads==before)
        Q.base.isMoving,held=true,true
        Q.base:StartMoving()
        for _,n in ipairs({10,-12,7.5}) do
            Q.anchor.left, Q.anchor.centerY=120+n,350-n
            Q.view.top, Q.child.top, Q.base.top=400-n,400-n,420-n
            step()
            assert(rows[1].x==76+n and rows[1].y==350-n)
        end
        Q.base.isMoving,held=false,false
        Q.anchor.left=140
        Q.base:StopMovingOrSizing()
        assert(rows[1].x==96)
        Q.anchor.left=141
        flush()
        assert(rows[1].x==97)
        before=Q.reads
        step(); step()
        assert(before==Q.reads and #timers==0)
    """)


def test_native_sizing_clips_before_questie_updates_inner_list(tracker):
    tracker.execute("""
        Q.base.isSizing,held=true,true
        Q.base:StartSizing("BOTTOMRIGHT")
        Q.base.height=77
        step()
        assert(#rows==0)
        Q.base:StopMovingOrSizing()
        Q.base:StartSizing("BOTTOMRIGHT")
        Q.base.height=78
        step()
        assert(rows[1].y==350)
        Q.base.height=160
        Q.anchor.centerY=307
        step()
        assert(#rows==0)
        Q.anchor.centerY=308
        step()
        assert(rows[1].y==308)
        -- Missed mouse up, while the host's flag is still true.
        held=false
        step(); flush()
        local before=Q.reads
        step(); step()
        assert(before==Q.reads and #timers==0)
    """)


@pytest.mark.parametrize("reason", [
    "Q.view:Hide()", "Q.base:Hide()", "Questie.db.profile.trackerEnabled=false",
    "Questie_BaseFrame={}", "Q.install(43); sync()", "adapter.OnDisable()",
])
def test_drag_stops_on_hide_disable_or_replacement(tracker, reason):
    tracker.execute(f"""
        Q.base.isMoving,held=true,true
        Q.base:StartMoving()
        Q.anchor.left=160
        step()
        assert(rows[1].x==116)
        {reason}
        step(); flush()
        local before=calls
        step(); step(); flush()
        assert(calls==before and #timers==0)
    """)


def test_old_drag_and_scale_callbacks_cannot_touch_a_new_activation(tracker):
    tracker.execute("""
        Q.base.isMoving,held=true,true
        Q.base:StartMoving()
        local drag,scale
        for _, f in ipairs(frames) do
            if f.OnUpdate then drag=f.OnUpdate end
            if f.events.UI_SCALE_CHANGED then scale=f.OnEvent end
        end
        adapter.OnDisable()
        start()
        local before=calls
        drag(); scale(nil,"UI_SCALE_CHANGED"); flush()
        assert(calls==before)
        Q.anchor.left=200
        step()
        assert(rows[1].x==156)
    """)


@pytest.mark.parametrize("resume", [True, False])
def test_combat_suspends_drag_until_connect_requests_fresh_rows(tracker, resume):
    tracker.globals().resume = resume
    tracker.execute("""
        Q.base.isSizing,held=true,true
        Q.base:StartSizing()
        local before=calls
        combat=true; event("PLAYER_REGEN_DISABLED")
        assert(not adapter.IsCurrent(rows[1].rowId,42))
        Q.anchor.left=140
        Q.view:Fire("OnVerticalScroll",10)
        Q.tracker:Update()
        step(); flush()
        assert(calls==before and not adapter.IsCurrent(rows[1].rowId,42))
        held=resume
        combat=false
        -- Connect reconciles all active trackers on PLAYER_REGEN_ENABLED.
        sync()
        assert(rows[1].x==96)
        Q.base.height=60
        step()
        if resume then assert(#rows==0) else assert(calls==before+1) end
    """)


def test_connect_can_recheck_incomplete_pool_on_entering_world(client):
    load_plugin(client)
    client.execute("""
        assert(adapter.IsAvailable()==false)
        Q.install(42)
        local getLine=Q.pool.GetLine
        Q.pool.GetLine=nil
        assert(adapter.IsAvailable()==false)
        assert(Q.reads==0 and #timers==0)
        Q.pool.GetLine=getLine
        -- Connect probes WAITING_UPSTREAM again on PLAYER_ENTERING_WORLD.
        start()
        assert(rows[1].questID==42 and #timers==0)
    """)


def test_empty_pool_at_login_receives_first_draw_later_without_polling(client):
    load_plugin(client)
    client.execute("""
        Q.install(42)
        local base,view,child=Q.base,Q.view,Q.child
        Questie_BaseFrame,TrackedQuestsScrollFrame,TrackedQuestsScrollChildFrame=nil,nil,nil
        Q.lines[1]=nil
        start()
        assert(#rows==0 and #timers==0)
        local before=calls
        for i=1,100 do step() end
        assert(calls==before and Q.reads==0)
        Questie_BaseFrame,TrackedQuestsScrollFrame,TrackedQuestsScrollChildFrame=base,view,child
        Q.add(1,43,360)
        Q.pool.HideUnusedLines()
        assert(rows[1].questID==43)
        Q.view:Fire("OnVerticalScroll",10)
        assert(rows[1].y==370)
    """)


def test_host_starts_switched_off_and_toggles_without_pool_reads_while_off(client):
    load_plugin(client)
    client.execute("""
        Q.install(42)
        Questie.db.profile.trackerEnabled=false
        function Q.tracker:Toggle()
            local profile=Questie.db.profile
            profile.trackerEnabled=not profile.trackerEnabled
            self:Update()
        end
        start()
        assert(#rows==0 and Q.reads==0)
        Q.tracker:Toggle()
        assert(rows[1].questID==42)
        Q.tracker:Toggle()
        assert(#rows==0)
        local reads=Q.reads
        flush()
        Q.line:SetQuest({Id=44})
        for i=1,100 do step() end
        assert(Q.reads==reads and #timers==0)
        Q.tracker:Toggle()
        assert(rows[1].questID==44)
    """)


def test_pool_survives_temporary_loss_and_recovers_on_host_update(tracker):
    tracker.execute("""
        local getLine=Q.pool.GetLine
        Q.pool.GetLine=nil
        Q.tracker:Update()
        assert(#rows==0)
        Q.pool.GetLine=getLine
        Q.tracker:Update()
        assert(rows[1].questID==42)
    """)


def test_unready_import_can_be_reprobed_instead_of_failing_login(client):
    load_plugin(client)
    client.execute("""
        Q.install(42)
        local import=QuestieLoader.ImportModule
        QuestieLoader.ImportModule=function() error("module pending") end
        assert(adapter.IsAvailable()==false)
        QuestieLoader.ImportModule=import
        start()
        assert(rows[1].questID==42)
    """)


def test_late_module_methods_are_observed_after_first_draw(client):
    load_plugin(client)
    client.execute("""
        Q.install(42)
        Q.tracker={}
        start()
        function Q.tracker:Update() end
        Q.pool.HideUnusedLines()
        flush()
        Q.anchor.centerY=370
        Q.tracker:Update()
        assert(rows[1].y==370)
    """)


def test_activation_failure_midway_through_hooks_does_not_duplicate_them(client):
    load_plugin(client)
    client.execute("""
        Q.install(42)
        local install=Q.view.HookScript
        function Q.view:HookScript(event,fn)
            install(self,event,fn)
            if event=="OnSizeChanged" then error("failed after installation") end
        end
        assert(not pcall(start))
        adapter.OnDisable()
        Q.view.HookScript=install
        start()
        local before=calls
        Q.view:Fire("OnSizeChanged")
        assert(calls==before+1)
        Q.view:Hide()
        assert(#rows==0 and calls==before+2)
        Q.view:Show()
        assert(rows[1].questID==42 and calls==before+3)
        Q.view:Fire("OnVerticalScroll",10)
        assert(rows[1].y==360 and calls==before+4)
    """)


def test_detached_or_malformed_expand_control_never_authorizes_a_click(tracker):
    tracker.execute("""
        Q.anchor.parent=UIParent
        assert(not adapter.IsCurrent(rows[1].rowId,42))
        sync()
        assert(#rows==0)
        Q.anchor.parent=Q.line
        Q.anchor.GetCenter=nil
        sync()
        assert(#rows==0)
    """)


def test_host_error_during_layout_cannot_revalidate_previous_slots(tracker):
    tracker.execute("""
        local id=rows[1].rowId
        local get=Q.pool.GetLine
        Q.pool.GetLine=function() error("host read failed") end
        -- Connect owns the pcall, clears rows and records a layout failure.
        assert(not pcall(adapter.GetRows))
        Q.pool.GetLine=get
        assert(not adapter.IsCurrent(id,42))
        sync()
        assert(adapter.IsCurrent(rows[1].rowId,42))
    """)


def test_tracker_redraw_can_wake_a_pool_still_missing_at_world_entry(client):
    client.execute("""
        local handle={}
        local api=NextConnectAPI
        function api.RegisterPlugin(m,a) meta,adapter=m,a; return handle end
        function api.GetPluginStatus(id)
            assert(id==meta.id)
            return {state=status}
        end
        function api.Invalidate(h)
            assert(h==handle and status=="WAITING_UPSTREAM")
            start()
            status="ACTIVE"
        end
    """)
    load_plugin(client)
    client.execute("""
        Q.install(42)
        local get=Q.pool.GetLine
        Q.pool.GetLine=nil
        status="WAITING_UPSTREAM"
        assert(not adapter.IsAvailable())
        assert(not adapter.IsAvailable())
        Q.pool.GetLine=get
        Q.tracker:Update()
        assert(status=="ACTIVE" and rows[1].questID==42 and calls==1)
        assert(#timers==0)
        adapter.OnDisable()
        Q.pool.GetLine=nil
        assert(not adapter.IsAvailable())
        status="USER_DISABLED"
        Q.pool.GetLine=get
        Q.tracker:Update()
        assert(calls==1)
    """)


def test_failure_mid_scan_cannot_leave_partially_published_rows(tracker):
    tracker.execute("""
        local id=rows[1].rowId
        Q.add(2,43,330)
        local get=Q.pool.GetLine
        Q.pool.GetLine=function(i)
            if i==2 then error("partial update") end
            return get(i)
        end
        assert(not pcall(adapter.GetRows))
        Q.pool.GetLine=get
        assert(not adapter.IsCurrent(id,42))
    """)


def test_quest_title_recycled_as_recipe_is_cleared_on_assignment(client):
    load_plugin(client)
    client.execute("""
        Q.install(42)
        function Q.line:SetRecipe(recipe) self.Recipe=recipe; self.Quest=nil end
        start()
        local id=rows[1].rowId
        Q.line:SetRecipe({Id=42})
        assert(#rows==0 and not adapter.IsCurrent(id,42))
    """)


def test_anchor_identifying_a_different_quest_expires_before_redraw(tracker):
    tracker.execute("""
        Q.anchor.questId=43
        assert(not adapter.IsCurrent(rows[1].rowId,42))
        sync()
        assert(#rows==0)
    """)


def test_per_line_layout_burst_scans_once_then_once_after_settling(tracker):
    tracker.execute("""
        for i=2,100 do
            local line=Q.add(i,100+i,350)
            if i>25 then line.mode="objective" end
        end
        sync()
        Q.reads=0
        for i=1,25 do
            local anchor=Q.lines[i].expandQuest
            anchor.left=140+i
            anchor:SetPoint()
        end
        assert(Q.reads==100, "synchronous GetLine calls: "..Q.reads)
        assert(rows[1].x==97 and #timers==1)
        local old=rows[25]
        assert(not adapter.IsCurrent(old.rowId,old.questID))
        assert(Q.reads==101)
        for i=1,25 do
            Q.lines[i]:Fire("OnSizeChanged",100,18)
            Q.lines[i].expandQuest:Fire("OnSizeChanged",16,16)
        end
        assert(Q.reads==101 and #timers==1)
        flush()
        assert(Q.reads==201 and #timers==0)
        assert(rows[25].x==121 and adapter.IsCurrent(old.rowId,old.questID))
    """)


def test_pending_row_layout_never_defers_host_redraw_scroll_resize_or_drag(tracker):
    tracker.execute("""
        Q.anchor:SetPoint()
        Q.anchor.left=150
        Q.anchor:SetPoint()
        assert(not adapter.IsCurrent(rows[1].rowId,42))
        Q.pool.HideUnusedLines()
        assert(rows[1].x==106)
        Q.anchor.left=160
        Q.anchor:SetPoint()
        Q.tracker:UpdateFormatting()
        assert(rows[1].x==116)
        Q.view.offset=10
        Q.view:Fire("OnVerticalScroll",10)
        assert(rows[1].y==360)
        Q.view.height=40
        Q.view:Fire("OnSizeChanged",200,40)
        assert(#rows==0)
        Q.view.height=100
        Q.view:Fire("OnSizeChanged",200,100)
        Q.base.isMoving,held=true,true
        Q.base:StartMoving()
        Q.anchor.left=170
        step()
        assert(rows[1].x==126)
        Q.base:Hide()
        assert(#rows==0)
        Q.base:Show()
        assert(rows[1].x==126)
        local prior=calls
        combat=true; event("PLAYER_REGEN_DISABLED")
        Q.anchor:SetPoint(); Q.tracker:Update(); step(); flush()
        assert(calls==prior and #timers==0)
    """)
