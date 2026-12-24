local story = require('external.mh.story')
story.run{
	hero = 'sethrak', threshold = 2, unlocks = 'morveth',
	chapters = {
		{title = 'THE FORBIDDEN ARCHIVE', foe = 'ankhsekh', stage = 'reincarnation', ai = 2,
		 text = 'Prince Sethrak has read that Mars once had oceans and that his dynasty is younger than its scripture. He needs a second witness.'},
		{title = 'THE IMPERIAL CHAMPION', foe = 'kharzun', stage = 'mars', ai = 4,
		 text = 'Kharzun has been sent to bring the heir home in whatever condition.',
		 choice = {prompt = 'KHARZUN KNEELS, WOUNDED', mercy = 'RAISE HIM AS AN EQUAL', force = 'DEMAND HIS OATH'}},
		{title = 'THE EDITOR', foe = 'sathrion', stage = 'sea', ai = 5,
		 text = 'Sathrion offers a history in which the prince was always right.',
		 choice = {prompt = 'A KINDER PAST IS OFFERED', mercy = 'KEEP THE TRUE ONE', force = 'ACCEPT THE EDIT'}},
		{title = 'THE BLACK CUBE', foe = 'thamuz', stage = 'cube', ai = 5,
		 text = 'Six faces: Authority, Hierarchy, Conquest, Assimilation, Sacrifice, Perpetuity. Behind them something maintains the dark.',
		 choice = {prompt = 'THE CUBE IS YOURS', mercy = 'DISMANTLE IT', force = 'COMMAND IT'}},
	},
	liberation = {title = 'THE EMPEROR WITHOUT A THRONE', text = 'The breeding vaults open. The lesser houses argue about water. Sethrak is not consulted, and finds he can sleep.'},
	dominion = {title = 'THE REFORMED EMPIRE', text = 'The new scripture is gentler than the old. It is still read aloud by guards.'},
}
