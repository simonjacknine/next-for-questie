local _, NS = ...
local api = _G.NextConnectAPI
if type(api) ~= "table" or api.apiMajor ~= 1 or type(api.RegisterPlugin) ~= "function" then return end

local id = "jacknine.next.questie"
local handle, reason

-- A redraw can be the first readiness signal after world entry. Connect
-- owns the enabled/compatible checks and gives us a context on success.
function NS.HostReady()
    local status = handle and api.GetPluginStatus(id)
    if not status or status.state ~= "WAITING_UPSTREAM" then return false end
    api.Invalidate(handle, "host_ready")
    return true
end

handle, reason = api.RegisterPlugin({
    id = id, logicalSourceId = "tracker:questie",
    title = "Questie", version = "1.0.0", apiMajor = 1, minApiMinor = 0,
    interfaces = {16001, 11509, 20506, 50504}, upstream = {"Questie"}, capabilities = {"trackerOverlay"},
    settings = {
        offset = {kind = "integer", scope = "account", default = 35, min = -240, max = 240},
    },
}, NS.Tracker)
return handle, reason
