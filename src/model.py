"""Evidence-based faction map and achievement risk assessment.

This is not a Steam achievement reader. Missing records are not completed
records, stage numbers are not an ordered success scale, and alternate faction
failure is not automatically an achievement lockout.
"""
SOURCES = {
    'daedra': {'title': 'Oblivion Walker requirements', 'url': 'https://www.trueachievements.com/a225165/oblivion-walker-achievement'},
    'civil': {'title': 'Civil War / War Hero walkthrough', 'url': 'https://www.trueachievements.com/game/the-elder-scrolls-v-skyrim-special-edition/walkthrough/4'},
    'vampire': {'title': 'Dawnguard achievement walkthrough', 'url': 'https://www.trueachievements.com/game/the-elder-scrolls-v-skyrim-special-edition/walkthrough/12'},
    'wolf': {'title': 'Werewolf achievement walkthrough', 'url': 'https://www.trueachievements.com/game/the-elder-scrolls-v-skyrim-special-edition/walkthrough/14'},
    'db': {'title': 'Destroy the Dark Brotherhood! quest', 'url': 'https://elderscrolls.fandom.com/wiki/Destroy_the_Dark_Brotherhood!'},
    'stalhrim': {'title': 'A New Source of Stalhrim', 'url': 'https://elderscrolls.fandom.com/wiki/A_New_Source_of_Stalhrim'},
    'land': {'title': 'Land Baron caveats', 'url': 'https://www.playstationtrophies.org/game/the-elder-scrolls-v-skyrim/trophy/60510-land-baron.html'},
    'mods': {'title': 'Bethesda achievement eligibility guidance', 'url': 'https://help.bethesda.net/app/answers/detail/a_id/39862/'},
    'thieves': {'title': 'Under New Management prerequisites', 'url': 'https://skyrim.fandom.com/wiki/Under_New_Management'},
}

ARTIFACTS = [
    ('DA01', "Azura's Star / The Black Star", 'Either star counts; this choice does not require another character.'),
    ('DA02', 'Ebony Mail', 'Complete Boethiah’s ritual and claim the reward; protect the quest route.'),
    ('DA03', 'Masque of Clavicus Vile', 'Keep Barbas alive. The Rueful Axe does not count.'),
    ('DA04', 'Oghma Infinium', 'Finish Discerning the Transmundane and take the book. Reading/consuming it does not undo an award.'),
    ('DA05', "Ring of Hircine / Savior’s Hide", 'Either normal reward counts. A two-reward exploit is conditional, not the baseline plan.'),
    ('DA06', 'Volendrung', 'Finish The Cursed Tribe and claim Malacath’s reward.'),
    ('DA07', "Mehrunes’ Razor", 'Sparing Silus forfeits the Razor; make a hard save before the choice.'),
    ('DA08', 'Ebony Blade', 'Acquiring it is the relevant goal; upgrading it by killing friends is not required for Oblivion Walker.'),
    ('DA09', 'Dawnbreaker', 'Complete Meridia’s quest and claim the sword.'),
    ('DA10', 'Mace of Molag Bal', 'Keep Logrolf available until the required ritual; killing him prematurely can fail the quest.'),
    ('DA11', 'Ring of Namira', 'Protect Eola and Verulus until the ritual and reward; rejecting the ritual can close the route.'),
    ('DA13', 'Spellbreaker', 'Finish The Only Cure and receive the shield.'),
    ('DA14', 'Sanguine Rose', 'Complete A Night to Remember and receive the staff.'),
    ('DA15', 'Wabbajack', 'Complete The Mind of Madness and receive the staff.'),
    ('DA16', 'Skull of Corruption', 'Allowing Erandur to destroy the skull forfeits it. Final stage 200 alone does not identify the outcome.'),
]


def build_model(save, catalog):
    definitions = {q['id'].lower(): q for q in catalog['quests'].values()}
    stats = {s['name']: s['value'] for s in save['stats']}
    globals_ = {catalog['globals'][fid]['id']: value for fid, value in save['globals'].items() if fid in catalog['globals']}

    def evidence(editor):
        definition = definitions.get(editor.lower())
        if definition is None:
            return {'editorId': editor, 'formId': None, 'questFlags': None, 'reachedStages': [], 'objectives': [],
                    'reason': 'Quest definition could not be resolved in the loaded core masters.'}, None
        state = save['quests'].get(definition['formId'])
        result = {'editorId': definition['id'], 'formId': definition['formId'], 'questFlags': None,
                  'reachedStages': [], 'objectives': [], 'reason': 'No saved QUST changeform for this quest.'}
        if state is not None:
            texts = {o['id']: o['text'] for o in definition['objectives']}
            result.update(questFlags=state['questFlags'], reachedStages=state['reachedStages'],
                          objectives=[{**o, 'text': texts.get(o['id'], '')} for o in state['objectives']],
                          reason='Saved quest flags, executed-stage bits, and objective states. Runtime tails are not interpreted.')
        return result, state

    def reached(editor, stage):
        return stage in evidence(editor)[0]['reachedStages']

    def done(editor):
        state = evidence(editor)[1]
        return bool(state and state['completed'] and not state['failed'])

    def node(editor, parents=(), achievement=None, title=None, note='', source=None):
        ev, state = evidence(editor)
        definition = definitions.get(editor.lower())
        status = 'unknown' if definition is None else 'unseen'
        if state is not None:
            if state['failed']:
                status = 'failed'
            elif state['completed']:
                status = 'completed'
            elif any(o['state'] == 1 for o in state['objectives']):
                status = 'active'
            else:
                ev['reason'] += ' Initialization/enabled state alone is not treated as player-started progress.'
        return {'id': editor, 'title': title or (definition['name'] if definition else editor) or editor,
                'status': status, 'parents': list(parents), 'achievement': achievement, 'note': note,
                'sources': [SOURCES[source]] if source else [], 'evidence': ev}

    tracks = []

    def chain(track_id, title, description, ids, achievements=None, notes=None):
        achievements, notes = achievements or {}, notes or {}
        nodes = [node(q, ids[i-1:i], achievements.get(q), note=notes.get(q, '')) for i, q in enumerate(ids)]
        track = {'id': track_id, 'title': title, 'description': description, 'nodes': nodes}
        tracks.append(track)
        return track

    main = chain('main', 'The Dragonborn', 'Main quest milestones. Side choices are not all achievement requirements.',
                 ['MQ101','MQ102','MQ103','MQ104','MQ105','MQ105Ustengrav','MQ106','MQ201','MQ202','MQ203','MQ204','MQ205','MQ206','MQ301','MQ303','MQ304','MQ305'],
                 {'MQ101':'Unbound','MQ103':'Bleak Falls Barrow','MQ105':'The Way of the Voice','MQ201':'Diplomatic Immunity',
                  'MQ205':'Elder Knowledge','MQ301':'The Fallen','MQ305':'Dragonslayer'})
    main['nodes'].insert(14, node('MQ302', ['MQ301'], title='Season Unending · conditional council',
                                note='Optional depending on Civil War progress. Hold transfers can bypass the fort battle needed for War Hero.', source='civil'))
    main['nodes'].append(node('MQPaarthurnax',['MQ206'],note='An optional Blades/Greybeards choice; killing Paarthurnax is not required for the named main-quest achievements.'))
    civil = {'id':'civil','title':'Civil War','description':'Imperial and Stormcloak stories diverge; the three Civil War achievements are shared.', 'nodes': [
        node('CW01A',achievement='Taking Sides',source='civil'),
        node('CW01B',achievement='Taking Sides',source='civil'),
        node('CW02A',['CW01A'],title='The Jagged Crown · Imperial'),
        node('CW02B',['CW01B'],title='The Jagged Crown · Stormcloak'),
        node('CW03',['CW02A','CW02B'],note='Either branch feeds this campaign step; both parents are not required.'),
        node('CWSiegeObj',['CW03'],title='Battle for Whiterun / siege record',note='The engine reuses this siege quest. Its completed flag alone is not proof of winning the entire war.'),
        node('CWMission03',['CWSiegeObj'],title='A False Front · campaign mission'),
        node('CWMission07',['CWMission03'],title='Compelling Tribute · campaign mission',note='Campaign ordering varies with side and hold ownership; this is a route overview, not a complete sequence of every fort.'),
        node('CWFortSiegeFort',['CWMission07'],title='Fort campaign · War Hero checkpoint',achievement='War Hero',note='A reused fort quest cannot prove which fort was captured. Verify Fort Greenwall or Sungard; other forts do not establish this achievement.',source='civil'),
        node('CWObj',['CWFortSiegeFort'],title='Resolve the Civil War',achievement='Hero of Skyrim',note='The campaign wrapper is distinct from individual reused siege quests.') ]}
    if done('CW01A'):
        civil['nodes'][1]['status'] = 'excluded'
        civil['nodes'][1]['note'] = 'Legion route chosen. Saved failure is an alternate-story exclusion, not a lost Taking Sides achievement.'
        civil['nodes'][3]['status'] = 'excluded'
    elif done('CW01B'):
        civil['nodes'][0]['status'] = 'excluded'
        civil['nodes'][2]['status'] = 'excluded'
    tracks.append(civil)
    chain('companions','The Companions','Guild milestones and the route to lycanthropy.',
          ['C00','C01','C03','C04','C05','C06'],
          {'C00':'Take Up Arms','C03':'Blood Oath','C06':'Glory of the Dead'},
          {'C03':'Werewolf Mastered requires all 11 werewolf perks, not just receiving the transformation.',
           'C06':'You can remain a werewolf after this quest. Finish mastery before giving up your last available transformation.'})
    chain('college','College of Winterhold','College story and achievement milestones.',
          ['MG01','MG02','MG03','MG04','mg06','MG05','MG07','MG08'],
          {'MG01':'Gatekeeper','mg06':'Revealing the Unseen','MG08':'The Eye of Magnus'})
    thieves = chain('thieves','Thieves Guild','Main story and four city-restoration branches converge on guild leadership.',
          ['TG00','TG01','TG02','TG03','TG04','TG05','TG06','TG07','TG08A','TG08B','TG09'],
          {'TG01':'Taking Care of Business','TG09':'Darkness Returns'},
          {'TG09':'Keeping the Skeleton Key delays this quest; returning it is a normal recovery path. The key does not count toward Oblivion Walker.'})
    for q, city in [('TGTQ01','Markarth'),('TGTQ02','Solitude'),('TGTQ03','Whiterun'),('TGTQ04','Windhelm')]:
        thieves['nodes'].append(node(q,['TG01'],note=f'Unlocked after five relevant small jobs in {city}. Riften jobs do not fill these four city requirements.'))
    thieves['nodes'].append(node('TGLeadership',['TG09','TGTQ01','TGTQ02','TGTQ03','TGTQ04'],achievement='One with the Shadows',note='Requires main-story completion and all four city special jobs.'))
    brotherhood = chain('brotherhood','Dark Brotherhood','The assassination route has achievements that the destruction route cannot replace.',
          ['DB01','DB02','DB02a','DB03','DB04','DB04a','DB05','DB06','DB07','DB08','DB09','DB10','DB11'],
          {'DB02':'With Friends Like These…','DB05':'Bound Until Death','DB11':'Hail Sithis!'})
    brotherhood['nodes'].append(node('DBDestroy',['DB01'],note='Killing Astrid in the shack starts this alternative. It closes the Brotherhood achievement storyline on this save branch.',source='db'))
    destroyed = any(s >= 10 for s in evidence('DBDestroy')[0]['reachedStages'])
    if destroyed:
        for n in brotherhood['nodes'][1:-1]:
            if n['status'] != 'completed':
                n['status'] = 'excluded'
                n['note'] += ' Destruction branch recorded.'
    dawn = {'id':'dawnguard','title':'Dawnguard / Volkihar','nodes': []}
    dawn['description'] = 'Both faction routes can earn the story achievements. Vampire Lord is not ordinary vampirism.'
    dawn['nodes'] = [node('DLC1VQ01',achievement='Awakening'),node('DLC1VQ02',['DLC1VQ01']),
                     node('DLC1HunterBaseIntro',['DLC1VQ02'],title='A New Order · Dawnguard'),
                     node('DLC1VampireBaseIntro',['DLC1VQ02'],title='The Bloodstone Chalice · Volkihar'),
                     node('DLC1VQ03Hunter',['DLC1HunterBaseIntro'],title='Prophet · Dawnguard'),
                     node('DLC1VQ03Vampire',['DLC1VampireBaseIntro'],title='Prophet · Volkihar'),
                     node('DLC1VQ04',['DLC1VQ03Hunter','DLC1VQ03Vampire'],note='Either faction branch can continue here.'),
                     node('DLC1VQ05',['DLC1VQ04'],achievement='Beyond Death'),
                     node('DLC1VQElder',['DLC1VQ05'],note='Also requires the other Elder Scroll; this links to main-quest exploration.'),
                     node('DLC1VQ06',['DLC1VQElder']),node('DLC1VQ07',['DLC1VQ06']),
                     node('DLC1VQ08',['DLC1VQ07'],achievement='Kindred Judgment',note='Keep Serana a vampire until Vampire Mastered is secured if you may need another Vampire Lord transformation.',source='vampire')]
    tracks.append(dawn)
    dragon = chain('dragonborn','Solstheim / Dragonborn','Story progression plus the vulnerable Stalhrim crafting route.',
          ['DLC2MQ01','DLC2MQ02','DLC2MQ03','DLC2MQ04','DLC2MQ05','DLC2MQ06'],
          {'DLC2MQ01':'Outlander','DLC2MQ02':'The Temple of Miraak','DLC2MQ04':'The Path of Knowledge','DLC2MQ06':'At the Summit of Apocrypha'})
    dragon['nodes'].append(node('DLC2SV02',['DLC2MQ03'],achievement='Stalhrim Crafter',note='Protect Deor, Fanari, and Baldor until the crafting unlock is secured. Ebony Smithing is a separate, trainable prerequisite.',source='stalhrim'))
    tracks.append({'id':'daedra','title':'The Daedric artifacts','nodes': []})
    tracks[-1]['description'] = 'Fifteen independent reward routes; quest completion and artifact awards are not interchangeable.'
    for q, artifact, note in ARTIFACTS:
        tracks[-1]['nodes'].append(node(q,achievement='Oblivion Walker',note=artifact + ' — ' + note,source='daedra'))
    tracks.append({'id':'hearthfire','title':'Hearthfire estates','description':'Three independent land routes. House construction and family achievements require more than these quest flags.',
                   'nodes':[node(q,title=title,achievement='Land Baron / Master Architect',note='Land purchase and completed three-wing construction are distinct; this utility quest alone is not enough evidence.',source='land')
                            for q,title in [('BYOHHouseFalkreath','Lakeview Manor · Falkreath'),('BYOHHouseHjaalmarch','Windstad Manor · Hjaalmarch'),('BYOHHousePale','Heljarchen Hall · The Pale')]]})

    risks = []
    def risk(key, title, status, achievement, reason, action, evidence_lines, sources):
        risks.append({'id':key,'title':title,'status':status,'achievement':achievement,'reason':reason,
                      'action':action,'evidence':evidence_lines,'sources':[SOURCES[s] for s in sources]})
    risk('brotherhood','Dark Brotherhood choice', 'blocked' if destroyed else 'clear',
         'With Friends Like These… · Bound Until Death · Hail Sithis!',
         'The destruction route is recorded; its alternative story does not award the Brotherhood storyline achievements.' if destroyed else 'No destruction-route choice is recorded in this save. The Brotherhood achievement path has not been shown to be closed.',
         'Use an earlier save before killing Astrid, or a separate character, if these achievements are still needed.' if destroyed else 'For the achievement route, join the Brotherhood when Astrid gives you the shack choice; do not choose to destroy it.',
         [f"DBDestroy reached stages: {evidence('DBDestroy')[0]['reachedStages'] or 'none'}",f"DB02 completed flag: {done('DB02')}"],['db'])
    lost, uncertain = [], []
    for q, stages, success, artifact in [('DA03',[155],200,'Masque of Clavicus Vile'),('DA07',[150,200],100,'Mehrunes’ Razor'),('DA11',[250,500],100,'Ring of Namira')]:
        if not reached(q,success) and any(reached(q,s) for s in stages):
            lost.append(artifact)
    if done('DA16'):
        uncertain.append('Waking Nightmare completed: final stage alone does not distinguish taking or destroying the skull.')
    definite_rewards = [artifact for q,artifact,_ in ARTIFACTS if q in ('DA09','DA14','DA15') and done(q)]
    risk('oblivion','Protect the 15-artifact route','risk','Oblivion Walker',
         ('Recorded lost reward routes: '+', '.join(lost)+'. The ordinary 15-route plan is reduced; a conditional Hircine double-reward exploit is not assumed.' if lost else 'No tested forfeiture choice is recorded. Most reward decisions are still ahead; quest counts alone do not prove 15 qualifying artifact awards.'),
         'Keep hard saves before Daedric decisions. Keep Barbas alive, obtain the Razor, protect the Namira ritual route, and take the Skull of Corruption if pursuing this achievement. Either Star and either normal Hircine reward qualify.',
         [f"Saved Daedric Quests Completed: {stats.get('Daedric Quests Completed', 'unknown')}",
          'Successful completed reward routes supported: '+(', '.join(definite_rewards) or 'none'),
          'Skeleton Key is excluded. Sold/stored/consumed artifacts are not automatically lost achievement credit.',
          *uncertain], ['daedra'])
    council = bool(evidence('MQ302')[0]['reachedStages'])
    risk('warhero','Take the qualifying fort before negotiating','risk','War Hero',
         ('Season Unending has saved stage evidence. Hold transfers and remaining fort opportunities need manual confirmation.' if council else 'No Season Unending council stages are recorded. This is a prevention warning, not evidence that War Hero is already missed.'),
         'On the Imperial route, prioritize the qualifying Fort Greenwall battle before the peace council. The other qualifying fort is Sungard. Confirm the Steam achievement before relying on a later campaign save.',
         [f"Legion joining completed: {done('CW01A')}",f"Stormcloak joining completed successfully: {done('CW01B')}",
          f"MQ302 council stages: {evidence('MQ302')[0]['reachedStages'] or 'none'}",
          'Reused siege/fort completion flags do not identify which hold was captured.'],['civil'])
    risk('factionchoice','Opposing faction content is not a lost achievement','clear','Taking Sides · Hero of Skyrim · Dawnguard story achievements',
         'The Civil War and Dawnguard factions have exclusive story content, but choosing one side does not by itself require a second character for their shared achievement milestones.',
         'Continue your chosen faction. Treat the fort-battle warning separately; do not restart merely because the Stormcloak joining quest failed.',
         [f"CW01B failed flag: {bool(evidence('CW01B')[1] and evidence('CW01B')[1]['failed'])}",
          f"CWPlayerAllegiance global: {globals_.get('CWPlayerAllegiance', 'unknown')}"],['civil','vampire'])
    risk('transformations','Plan both supernatural mastery achievements','risk','Werewolf Mastered · Vampire Mastered',
         'Both can be earned on one character. Ordinary vampire race status does not prove Vampire Lord access. No mastery perks are recorded in this sample.' if not stats.get('NumVampirePerks',0) and not stats.get('NumWerewolfPerks',0) else 'Mastery counters are recorded below. Transformation access and past restoration choices require separate evidence.',
         'Earn all 11 werewolf perks before surrendering your final lycanthropy grant. Aela has only one restoration after the initial grant. Keep Serana a vampire until all 11 Vampire Lord perks are secured if you may need her transformation offer.',
         [f"Race: {save['meta']['race']}",f"Saved vampire perks: {stats.get('NumVampirePerks','unknown')} / 11",
          f"Saved werewolf perks: {stats.get('NumWerewolfPerks','unknown')} / 11",
          f"Days as a Werewolf: {stats.get('Days as a Werewolf','unknown')}",
          'Serana cure state, Aela restoration history, and learned transformation spells are not decoded by this reader.'],['wolf','vampire'])
    risk('stalhrim','Protect the Skaal crafting unlock','unknown','Stalhrim Crafter',
         'An unfinished or absent Stalhrim quest is not a lockout. NPC survival and the crafting-unlock flag have not been decoded.',
         'Before progressing in Solstheim, keep Deor Woodcutter, Fanari Strong-Voice, and Baldor Iron-Shaper alive until A New Source of Stalhrim unlocks crafting. Train Ebony Smithing when needed.',
         [f"DLC2SV02 completed: {done('DLC2SV02')}",f"StalhrimItemsCrafted: {stats.get('StalhrimItemsCrafted','unknown')}",
          f"Solstheim Locations Discovered: {stats.get('Solstheim Locations Discovered','unknown')}"],['stalhrim'])
    risk('estates','Falkreath land access needs an in-game check','unknown','Land Baron · Master Architect',
         'Helvard’s death before purchasing Lakeview can affect land access. The save reader does not resolve his survival, Falkreath disposition, or political recovery conditions.',
         'Secure the Falkreath plot before killing Helvard if pursuing all three estates. Do not restart based on this warning: verify the steward’s sale dialogue and possible recovery first.',
         [f"Houses Owned statistic: {stats.get('Houses Owned','unknown')} (not a complete Hearthfire plot/build audit)",
          'Actor survival, disposition, land ownership, and wing construction require additional verification.'],['land'])
    risk('thieves','Guild restoration remains a normal progression task','clear','Darkness Returns · One with the Shadows',
         'Keeping the Skeleton Key delays completion; it is not an irreversible failure. Four city special jobs and the main story converge on leadership.',
         'Return the Skeleton Key when ready, do five jobs in each of Markarth/Solitude/Whiterun/Windhelm, finish their special jobs, then Under New Management. Do not apply obsolete pre-patch armor-loss warnings to SE.',
         [f"TG09 completed: {done('TG09')}",f"TGLeadership completed: {done('TGLeadership')}",
          'The tree tracks special jobs, not the five-per-city hidden job counters.'],['thieves'])
    risk('eligibility','Steam unlocks and achievement eligibility are separate','unknown','All achievements',
         'This dashboard reads game-save evidence, not Steam account achievements. The loaded list contains official base/DLC/Creation content, but save flags do not prove historical achievement eligibility.',
         'Check Steam’s achievement list for already-earned awards. Official Creation Club content alone does not disable achievements; other mods may under the standard rules.',
         ['No Steam API/account achievement query was performed.','Plugin names: '+', '.join(save['meta']['plugins'])],['mods'])
    all_nodes = [n for t in tracks for n in t['nodes']]
    blocked = sum(r['status'] == 'blocked' for r in risks)
    summary = {'tracked':len(all_nodes),'completed':sum(n['status']=='completed' for n in all_nodes),
               'active':sum(n['status']=='active' for n in all_nodes),'blocked':blocked,
               'risks':sum(r['status']=='risk' for r in risks),
               'verdict':('A route lockout is recorded; review recovery options.' if blocked else
                          'A Daedric reward route was forfeited; review earlier saves and remaining artifact options.' if lost else
                          'No tested irreversible quest-choice lockout found. No restart is justified by the decoded evidence.')}
    meta = dict(save['meta'])
    meta['warnings'] = ['Latest available save is '+meta['savedAt'][:10]+', not a save from today.'] if meta['savedAt'][:10] != meta['analyzedAt'][:10] else []
    return {'meta':meta,'stats':save['stats'],'summary':summary,'tracks':tracks,'risks':risks,
            'validation':save['validation'],
            'limitations':[
                'This is a bounded quest-choice audit, not certification that every achievement remains obtainable. NPC survival, script variables, and some world-state conditions remain unresolved.',
                'Completed means the quest completed flag is saved without its failed flag. It does not mean the matching Steam achievement unlocked.',
                'Active means a displayed, unfinished objective was saved. Initialization stages and enabled flags alone are not classified as active.',
                'Unseen means no player-facing saved progress was established; it does not prove a quest is available or an NPC is alive.',
                'Tree links summarize major story routes and achievement dependencies. Civil War radiant ordering varies; they are not an exhaustive graph of every prerequisite.',
                'Only base game, Dawnguard, Hearthfire, and Dragonborn achievement routes are modeled. Creation Club side quests and arbitrary mod quests are not achievement-audited.',
                'Earlier saves can often recover a missed achievement. Steam achievements already unlocked remain earned across characters; a restart is not the only recovery method.',
                'No save is edited. The parser reads QUST prefixes, miscellaneous statistics, and global variables; it does not interpret Papyrus runtime state or actor death records.'
            ]}
