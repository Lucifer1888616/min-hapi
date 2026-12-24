-- Min-Hapi: unlocks, content settings, extra menu screens and match rules.
mh = mh or {}

local SAVE = 'save/mh_progress.json'
local ARCHON_ORDER = {'nephrax', 'khemur', 'sathrion', 'morveth', 'zelkara', 'thamuz'}

local function load()
	local f = io.open(SAVE, 'r')
	local t = {}
	if f then
		local s = f:read('*all')
		f:close()
		if s ~= '' then t = jsonDecode(SAVE) or {} end
	end
	t.unlocked = t.unlocked or {}
	t.options = t.options or {}
	t.arcadeClears = t.arcadeClears or 0
	if t.options.blood == nil then t.options.blood = true end
	if t.options.violent == nil then t.options.violent = true end
	return t
end

mh.data = load()

function mh.save()
	local f = io.open(SAVE, 'w+')
	if f then
		f:write(jsonEncode(mh.data))
		f:close()
	end
end

function mh.unlocked(key)
	return mh.data.unlockAll == true or mh.data.unlocked[key] == true
end

function mh.unlock(key)
	mh.data.unlocked[key] = true
	mh.save()
end

function mh.on_clear(mode)
	if mode == 'arcade' then
		mh.data.arcadeClears = mh.data.arcadeClears + 1
		mh.data.unlocked.minhapi = true
		for _, k in ipairs(ARCHON_ORDER) do
			if not mh.data.unlocked[k] and mh.data.arcadeClears > 1 then
				mh.data.unlocked[k] = true
				break
			end
		end
	elseif mode == 'bossrush' then
		mh.data.unlocked.aionnull = true
	end
	mh.save()
end

-- content settings are pushed into every fighter as maps read by their states
local function apply_content_settings()
	if roundState() > 1 then return end
	for pn = 1, 2 do
		if player(pn) then
			mapSet('noblood', mh.data.options.blood and 0 or 1)
			mapSet('noviolence', mh.data.options.violent and 0 or 1)
		end
	end
end
hook.add('loop', 'minhapi.content', apply_content_settings)

require('external.mh.screens')
require('external.mh.modes')
