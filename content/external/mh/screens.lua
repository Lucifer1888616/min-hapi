-- Encyclopedia, Sacred Archives, Gallery and content settings.
local ui = require('external.mh.ui')
local lore = require('external.mh.lore')

local function leave()
	return nil
end

local function encyclopedia()
	local sel = 1
	while true do
		local names = {}
		for i, f in ipairs(lore.fighters) do
			names[i] = (f.locked and not mh.unlocked(f.key)) and '??????' or f.name
		end
		sel = ui.list('CHARACTER ENCYCLOPEDIA', names, nil, sel) or 0
		if sel == 0 then break end
		local f = lore.fighters[sel]
		if names[sel] ~= '??????' then
			ui.read(f.name, f.body)
		end
	end
end

local function archives()
	local sel = 1
	while true do
		local names = {}
		for i, b in ipairs(lore.books) do
			names[i] = (b.clears or 0) > mh.data.arcadeClears and not mh.data.unlockAll
				and 'SEALED (CLEAR ARCADE ' .. b.clears .. 'X)' or b.title
		end
		sel = ui.list('SACRED ARCHIVES', names, nil, sel) or 0
		if sel == 0 then break end
		if not names[sel]:find('^SEALED') then
			ui.read(lore.books[sel].title, lore.books[sel].body)
		end
	end
end

local function gallery()
	local sel = 1
	while true do
		local function onoff(v) return v and 'ON' or 'OFF' end
		local entries = {'ARCHONS AND ENDINGS', 'BLOOD EFFECTS: ' .. onoff(mh.data.options.blood),
			'DESTRUCTIVE SEVERANCES: ' .. onoff(mh.data.options.violent),
			'CRT SCANLINES (ON RESTART): ' .. onoff(#gameOption('Video.ExternalShaders') > 0),
			'UNLOCK EVERYTHING: ' .. onoff(mh.data.unlockAll)}
		sel = ui.list('GALLERY AND CONTENT SETTINGS', entries, 'A/ENTER: SELECT   B/ESC: BACK', sel) or 0
		if sel == 0 then break end
		if sel == 1 then
			local names, open = {}, {}
			for i, f in ipairs(lore.fighters) do
				open[i] = mh.data.unlockAll or (mh.data.endings or {})[f.key]
				names[i] = open[i] and f.name or 'ENDING NOT YET SEEN'
			end
			local k = ui.list('ENDINGS', names)
			if k and open[k] then ui.read(lore.fighters[k].name, lore.fighters[k].ending) end
		elseif sel == 2 then
			mh.data.options.blood = not mh.data.options.blood
		elseif sel == 3 then
			mh.data.options.violent = not mh.data.options.violent
		elseif sel == 4 then
			local on = #gameOption('Video.ExternalShaders') > 0
			modifyGameOption('Video.ExternalShaders', on and {} or {'external/shaders/Scanline'})
			saveGameOption(getCommandLineValue('-config'))
		elseif sel == 5 then
			mh.data.unlockAll = not mh.data.unlockAll
			mh.save()
			main.f_unlock(false)
		end
		mh.save()
	end
end

main.t_itemname['encyclopedia'] = function() return function() encyclopedia() end end
main.t_itemname['archives'] = function() return function() archives() end end
main.t_itemname['gallery'] = function() return function() gallery() end end
