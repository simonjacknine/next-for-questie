local _, NS = ...
local Tracker = {}
NS.Tracker = Tracker

local EPSILON = 0.001
local strata = {BACKGROUND=true, LOW=true, MEDIUM=true, HIGH=true, DIALOG=true}
local active, waiting

local function readable(value)
    return not (issecretvalue and issecretvalue(value))
end

local function object(value)
    return readable(value) and type(value) == "table"
end

local function number(n)
    return readable(n) and type(n) == "number" and n == n and math.abs(n) < math.huge
end

local function integer(n, low, high)
    return number(n) and n >= low and n <= high and n % 1 == 0
end

local function pool()
    if not object(Questie) or not object(Questie.db) or not object(Questie.db.profile)
        or not object(QuestieLoader)
        or type(QuestieLoader.ImportModule) ~= "function" then return end
    local enabled = Questie.db.profile.trackerEnabled
    if not readable(enabled) or type(enabled) ~= "boolean" then return end
    local lines = QuestieLoader:ImportModule("TrackerLinePool")
    if object(lines) and type(lines.GetHighestIndex) == "function"
        and type(lines.GetLine) == "function" then return lines, enabled end
end

local function count(lines)
    local n = lines.GetHighestIndex()
    if not integer(n, 0, 2147483647) then return 0 end
    return math.min(250, n)
end

local function quest(line)
    if object(line) and readable(line.mode) and line.mode == "quest" and object(line.Quest)
        and integer(line.Quest.Id, 1, 2147483647) and object(line.expandQuest) then
        local anchorID = line.expandQuest.questId
        if readable(anchorID) and (anchorID == nil or anchorID == line.Quest.Id) then return line.Quest.Id end
    end
end

local function visible(frame)
    if not object(frame) or type(frame.IsVisible) ~= "function" then return false end
    local shown = frame:IsVisible()
    return readable(shown) and shown == true
end

local function scale(frame, parent)
    local value = frame.GetEffectiveScale and frame:GetEffectiveScale()
    if number(value) and value > 0 then return value / parent end
end

-- Some versions only expose the scroll frame through the line's parents.
local function viewport(line)
    local child = line.GetParent and line:GetParent()
    if object(child) and child ~= UIParent and child.GetParent then
        local view = child:GetParent()
        if object(view) and view.GetScrollChild then return view end
    end
end

local function edges(frame, parent)
    if frame == UIParent or not visible(frame) then return end
    local factor = scale(frame, parent)
    local low, high = frame.GetBottom and frame:GetBottom(), frame.GetTop and frame:GetTop()
    if factor and number(low) and number(high) then return low * factor, high * factor, factor end
end

local function bounds(state, view)
    local screen, parent = UIParent:GetHeight(), UIParent:GetEffectiveScale()
    if not number(screen) or screen <= 0 or not number(parent) or parent <= 0 then return end
    local base = _G.Questie_BaseFrame
    if not view then
        -- A detached scroll child must never become a full-screen tracker.
        if state.scrolled or base or _G.TrackedQuestsScrollChildFrame then return end
        return {bottom=0, top=screen, parent=parent, shift=0, flat=true}
    end
    local bottom, top, factor = edges(view, parent)
    if not bottom or not view.GetScrollChild then return end
    local child = view:GetScrollChild()
    local named = _G.TrackedQuestsScrollChildFrame
    if not visible(child) or (named and named ~= child) then return end
    -- A scroll callback can precede the child layout. Add only the distance
    -- which the child has not yet travelled, before clipping to the outer frame.
    local shift = 0
    if view.GetVerticalScroll then
        local offset = state.scroll or view:GetVerticalScroll()
        local childTop, childScale = child:GetTop(), scale(child, parent)
        if not number(offset) or not number(childTop) or not childScale then return end
        shift = top + offset * factor - childTop * childScale
    end
    if base ~= nil then
        local low, high = edges(base, parent)
        if not low then return end
        bottom, top = math.max(bottom, low), math.min(top, high)
    end
    bottom, top = math.max(0, bottom), math.min(screen, top)
    if bottom >= top then return end
    return {bottom=bottom, top=top, parent=parent, shift=shift, child=child}
end

local function measure(line, id, offset, area)
    local anchor = line.expandQuest
    if not area or not visible(line) or not visible(anchor) then return end
    if not area.flat and (not line.GetParent or line:GetParent() ~= area.child) then return end
    if anchor.GetParent and anchor:GetParent() ~= line then return end
    if not anchor.GetLeft or not anchor.GetHeight or not anchor.GetCenter
        or not line.GetFrameLevel or not anchor.GetFrameLevel or not line.GetFrameStrata then return end
    local factor = scale(anchor, area.parent)
    local left, height = anchor:GetLeft(), anchor:GetHeight()
    local _, center = anchor:GetCenter()
    if not factor or not number(left) or not number(center) or not number(height) or height <= 0 then return end
    local size = (area.flat and 22 or height) * factor
    -- Legacy Questie placement anchored RIGHT. Connect takes the center and
    -- places its button one level above the supplied frame level.
    local x = (left - 1 - offset) * factor - size / 2
    local y = center * factor + area.shift
    if size < 8 or size > 64 or not number(x) or math.abs(x) > 65536 or not number(y) then return end
    if y + size / 2 > area.top + EPSILON then
        -- The expand control starts one unit above a flush first title.
        local title, titleScale = line:GetTop(), scale(line, area.parent)
        if y + size / 2 - factor > area.top + EPSILON or not number(title) or not titleScale
            or title * titleScale + area.shift > area.top + EPSILON then return end
        y = area.top - size / 2
    end
    if y - size / 2 < area.bottom - EPSILON or math.abs(y) > 65536 then return end
    local parentLevel, level, layer = line:GetFrameLevel(), anchor:GetFrameLevel(), line:GetFrameStrata()
    if not integer(parentLevel, 0, 10000) or not integer(level, 0, 10000)
        or not readable(layer) or not strata[layer] then return end
    return {questID=id, x=x, y=y, size=size, strata=layer, level=math.max(parentLevel, level)}
end

-- Host redraw boundaries and moving containers always publish immediately.
-- One trailing check catches positions resolved after the last callback.
local function layout(state)
    if active ~= state or InCombatLockdown() then return end
    state.context.SyncRows()
    if active ~= state or state.pending then return end
    local function finish()
        if active ~= state or state.pending ~= finish then return end
        state.pending = nil
        if not InCombatLockdown() then state.context.SyncRows() end
    end
    state.pending = finish
    C_Timer.After(0, finish)
end

-- HookScript and hooksecurefunc have no general detach operation. Each host
-- object gets one permanent relay. Only the current set of observed objects
-- can signal the current activation. No relay keeps a context alive.
local installed = setmetatable({}, {__mode = "k"})
local function changed(source)
    if active and active.watching[source] then
        layout(active)
    elseif waiting and waiting[source] and not InCombatLockdown() then
        if not NS.HostReady() then waiting = nil end
    end
end

-- Questie positions many titles in one pass. The first point/size change
-- starts a layout, the remaining ones share its recheck. IsCurrent still
-- measures the actual slot if the user clicks before the final redraw.
local function rowLayout(source)
    if active and not active.pending and active.watching[source] then layout(active) end
end

local function rowChanged(source)
    if active and active.watching[source] and not InCombatLockdown() then
        active.context.SyncRows()
    end
end

local function scroll(view, offset)
    local state = active
    if not state or state.view ~= view or InCombatLockdown() then return end
    state.scroll = offset
    state.context.SyncRows()
    state.scroll = nil
end

-- Record each attempted hook before calling out. A failing host may have
-- installed it already. Retries can still finish the remaining hooks.
local function hooksFor(source)
    local hooks = installed[source]
    if not hooks then
        hooks = {}
        installed[source] = hooks
    end
    return hooks
end

local function watchFrame(watching, frame, kind)
    if not object(frame) or frame == UIParent then return end
    watching[frame] = true
    local hooks = hooksFor(frame)
    if hooks.ready then return end
    local function script(name, callback)
        if not hooks[name] and type(frame.HookScript) == "function" then
            hooks[name] = true
            frame:HookScript(name, callback)
        end
    end
    local function hook(name, callback)
        if not hooks[name] and type(hooksecurefunc) == "function" and type(frame[name]) == "function" then
            hooks[name] = true
            hooksecurefunc(frame, name, callback or changed)
        end
    end
    local row = kind == "line" or kind == "anchor"
    script("OnHide", row and rowChanged or changed)
    script("OnShow", row and rowChanged or changed)
    script("OnSizeChanged", row and rowLayout or changed)
    hook("SetPoint", row and rowLayout or changed)
    hook("SetScale", row and rowChanged or changed)
    if kind == "base" then
        hook("StartMoving")
        hook("StartSizing")
        hook("StopMovingOrSizing")
    elseif kind == "view" then
        script("OnVerticalScroll", scroll)
        hook("SetScrollChild")
    elseif kind == "line" then
        hook("SetQuest", rowChanged)
        hook("SetRecipe", rowChanged)
        hook("SetMode", rowChanged)
    end
    hooks.ready = true
end

local function watchModule(watching, module, methods)
    if not object(module) or type(hooksecurefunc) ~= "function" then return end
    watching[module] = true
    local hooks = hooksFor(module)
    -- ImportModule can return a table before its methods have been defined.
    -- The pool uses dot calls, so its callbacks do not receive a self.
    for _, method in ipairs(methods) do
        if not hooks[method] and type(module[method]) == "function" then
            hooks[method] = true
            hooksecurefunc(module, method, function() changed(module) end)
        end
    end
end

local poolMethods = {"ResetLinesForChange", "HideUnusedLines", "RefreshHighlight"}
local trackerMethods = {"UpdateFormatting", "Update"}
local driver

local function watchTracker(watching)
    if not object(QuestieLoader) or type(QuestieLoader.ImportModule) ~= "function" then return end
    local ok, tracker = pcall(QuestieLoader.ImportModule, QuestieLoader, "QuestieTracker")
    if ok then watchModule(watching, tracker, trackerMethods) end
end

local function stopDrag(state)
    if state and state.drag then
        state.drag = nil
        driver:SetScript("OnUpdate", nil)
    end
end

-- Questie stops and restarts native sizing every 120 ms. Its flags stay
-- true between ticks. Recheck on each sync, including combat recovery.
local function followDrag(state, base, view)
    if not object(base) or not (base.isMoving == true or base.isSizing == true)
        or not visible(base) or not visible(view)
        or (IsMouseButtonDown and not IsMouseButtonDown()) then
        stopDrag(state)
        return
    end
    if state.drag then return end
    local function step()
        if active ~= state or state.drag ~= step then return end
        if InCombatLockdown() then stopDrag(state); return end
        state.context.SyncRows()
    end
    state.drag = step
    driver:SetScript("OnUpdate", step)
end

function Tracker.IsAvailable()
    local ok, lines = pcall(pool)
    waiting = nil
    if ok and lines then return true end
    waiting = {}
    watchTracker(waiting)
    return false
end

function Tracker.OnEnable(context)
    local state = {context=context, watching={}}
    active = state
    driver = driver or CreateFrame("Frame", nil, UIParent)
    driver:SetScript("OnEvent", function(_, event)
        if active ~= state then return end
        if event == "PLAYER_REGEN_DISABLED" then
            stopDrag(state)
            state.pending = nil
        else
            layout(state)
        end
    end)
    driver:RegisterEvent("UI_SCALE_CHANGED")
    driver:RegisterEvent("PLAYER_REGEN_DISABLED")
end

function Tracker.OnDisable()
    stopDrag(active)
    active, waiting = nil, nil
    if driver then
        driver:UnregisterEvent("UI_SCALE_CHANGED")
        driver:UnregisterEvent("PLAYER_REGEN_DISABLED")
        driver:SetScript("OnEvent", nil)
    end
end

function Tracker.GetRows()
    local state, rows = active, {}
    if not state or InCombatLockdown() then return rows end
    -- If a later host read raises, Connect clears the whole layout. Do not
    -- authorize the successfully measured prefix of a failed update.
    state.slots = nil
    local lines, enabled = pool()
    if not lines then stopDrag(state); return rows end
    local offset = state.context.GetSettings().offset
    local watching, slots = {}, {}
    watchModule(watching, lines, poolMethods)
    watchTracker(watching)
    local view, base, area = _G.TrackedQuestsScrollFrame, _G.Questie_BaseFrame
    -- Questie's slash toggle refreshes the same tracker. Keep its module
    -- callbacks even while disabled or before the first lines exist.
    for i = 1, enabled and count(lines) or 0 do
        local line = lines.GetLine(i)
        local id = quest(line)
        if id or (object(line) and installed[line]) then
            watchFrame(watching, line, "line")
            watchFrame(watching, line.expandQuest, "anchor")
        end
        if id then
            if not area then
                view = view or viewport(line)
                state.scrolled = state.scrolled or view ~= nil
                area = bounds(state, view)
                if not area then break end
            end
            local row = measure(line, id, offset, area)
            if row then
                row.rowId = "questie:" .. i
                slots[row.rowId] = {index=i, line=line, anchor=line.expandQuest, row=row}
                rows[#rows + 1] = row
                if #rows == 32 then break end
            end
        end
    end
    watchFrame(watching, base, "base")
    watchFrame(watching, view, "view")
    watchFrame(watching, _G.TrackedQuestsScrollChildFrame or (area and area.child))
    if state.view ~= view or state.base ~= base or state.pool ~= lines then
        state.pending = nil
        stopDrag(state)
    end
    if active ~= state then return {} end
    state.view, state.base, state.pool, state.watching = view, base, lines, watching
    if enabled then followDrag(state, base, view) else stopDrag(state) end
    state.slots = slots
    return rows
end

function Tracker.IsCurrent(rowId, questID)
    if InCombatLockdown() then return false end
    local state = active
    local slot = state and state.slots and state.slots[rowId]
    if not slot or slot.row.questID ~= questID then return false end
    local lines, enabled = pool()
    if not enabled or lines ~= state.pool or slot.index > count(lines) then return false end
    local line = lines.GetLine(slot.index)
    if line ~= slot.line or quest(line) ~= questID or line.expandQuest ~= slot.anchor then return false end
    local view = _G.TrackedQuestsScrollFrame or viewport(line)
    if view ~= state.view or _G.Questie_BaseFrame ~= state.base then return false end
    local row = measure(line, questID, state.context.GetSettings().offset, bounds(state, view))
    return row ~= nil and row.size == slot.row.size and row.strata == slot.row.strata and row.level == slot.row.level
        and math.abs(row.x - slot.row.x) <= EPSILON and math.abs(row.y - slot.row.y) <= EPSILON
end
