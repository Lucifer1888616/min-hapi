-- Small text-screen toolkit shared by the Min-Hapi menus and story choices.
local ui = {}

local function text(font, align, x, y, str)
	local t = textImgNew()
	textImgSetFont(t, motif.Fnt[font] or motif.Fnt[0])
	textImgSetAlign(t, align)
	textImgSetPos(t, x, y)
	textImgSetLocalcoord(t, 320, 224)
		-- glyphs are not rescaled by the line above, only positions are
		textImgSetScale(t, 240 / 224, 240 / 224)
	textImgSetText(t, str)
	return t
end

local function fonts()
	if not ui.small then
		ui.small = fontNew('font/mh-small.def')
		ui.gold = fontNew('font/mh-gold.def')
	end
end

function ui.draw(str, x, y, gold, align)
	fonts()
	local key = str .. '|' .. x .. '|' .. y .. '|' .. tostring(gold) .. '|' .. tostring(align)
	ui.cache = ui.cache or {}
	local t = ui.cache[key]
	if not t then
		t = textImgNew()
		textImgSetFont(t, gold and ui.gold or ui.small)
		textImgSetLocalcoord(t, 320, 224)
		-- glyphs are not rescaled by the line above, only positions are
		textImgSetScale(t, 240 / 224, 240 / 224)
		textImgSetAlign(t, align or 1)
		textImgSetPos(t, x, y)
		textImgSetText(t, str)
		ui.cache[key] = t
	end
	textImgDraw(t)
end

function ui.wrap(str, width)
	local lines = {}
	for para in (str .. '\n'):gmatch('(.-)\n') do
		local line = ''
		for word in para:gmatch('%S+') do
			if #line + #word + 1 > width and line ~= '' then
				table.insert(lines, line)
				line = word
			else
				line = line == '' and word or (line .. ' ' .. word)
			end
		end
		table.insert(lines, line)
	end
	return lines
end

function ui.pressed(keys)
	return getInput(-1, keys)
end

function ui.back()
	return esc() or getInput(-1, {'b'})
end

function ui.confirm()
	return getInput(-1, {'a', 's'})
end

-- Frame: clear, draw with fn, present.
function ui.frame(fn)
	clearColor(8, 2, 20)
	fn()
	refresh()
end

-- Vertical list; returns the chosen index or nil when backed out.
function ui.list(title, entries, hint, start)
	local sel = start or 1
	ui.frame(function() end)
	while true do
		if ui.pressed({'U'}) then sel = (sel - 2) % #entries + 1 end
		if ui.pressed({'D'}) then sel = sel % #entries + 1 end
		if ui.back() then return nil end
		if ui.confirm() then return sel end
		local top = math.max(1, math.min(sel - 7, #entries - 14))
		ui.frame(function()
			ui.draw(title, 160, 10, true, 0)
			for i = top, math.min(#entries, top + 14) do
				ui.draw(entries[i], 24, 30 + (i - top) * 11, i == sel)
			end
			ui.draw(hint or 'A/ENTER: OPEN   B/ESC: BACK', 160, 208, false, 0)
		end)
	end
end

-- Paged reader.
function ui.read(title, body)
	local lines = ui.wrap(body, 48)
	local per = 15
	local pages = math.max(1, math.ceil(#lines / per))
	local page = 1
	ui.frame(function() end)
	while true do
		local nextPage = ui.confirm()
		if nextPage and page == pages then return end
		if nextPage or ui.pressed({'R', 'D'}) then page = math.min(pages, page + 1) end
		if ui.pressed({'L', 'U'}) then page = math.max(1, page - 1) end
		if ui.back() then return end
		ui.frame(function()
			ui.draw(title, 160, 10, true, 0)
			for i = 1, per do
				local l = lines[(page - 1) * per + i]
				if l and l ~= '' then ui.draw(l, 16, 28 + (i - 1) * 11) end
			end
			ui.draw('PAGE ' .. page .. '/' .. pages .. '   A/ENTER: CONTINUE   B/ESC: BACK', 160, 208, false, 0)
		end)
	end
end

return ui
