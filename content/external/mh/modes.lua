-- Boss Challenge and Tournament: arcade-style modes driven by their own scripts.
local function mode(name, script)
	main.t_itemname[name] = function(t, item)
		main.t_itemname['arcade']({{itemname = 'arcade'}}, 1)
		main.makeRoster = false
		main.aiRamp = false -- these scripts set each opponent's level themselves
		main.stageOrder = false
		main.motif.challenger = false
		main.motif.hiscore = false
		main.storyboard.intro = false
		main.luaPath = script
		textImgSetText(motif.select_info.title.TextSpriteData,
			name == 'bossrush' and 'BOSS CHALLENGE' or 'TOURNAMENT MODE')
		setGameMode(name)
		return start.f_selectMode
	end
end

mode('bossrush', 'external/mh/boss.lua')
mode('tournament', 'external/mh/tournament.lua')
