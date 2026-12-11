# Format and interpretation notes

Verified on one Skyrim SE v12 save with form version 78. The source contained 40,749 changeforms, 744 QUST records, 13,532 FormIDs, 108 miscellaneous statistics, and a 13,288,926-byte decompressed body. The changeform end boundary matched the next global-data table. This is evidence for this sample, not broad version compatibility.

The parser reads the header and RGBA screenshot length, decompresses the body, resolves three-byte RefIDs against the one-based FormID array/default/dynamic namespaces, and parses optional QUST prefixes. Quest flags: completed `0x2`, failed `0x40`, enabled `0x1`, tracked `0x800`. Stage records count as executed only when their flag has bit 0 set. Objectives store IDs and state codes (0 dormant, 1 displayed, 2 completed, 3 completed/displayed, 4 failed, 5 failed/displayed). Runtime tails remain uninterpreted. Statistics are unsigned 32-bit values.

Core ESM records supply editor IDs, names, objective text and stage metadata. Plugin master indices are resolved against the save load order; English localized text comes from the installed interface BSA. The parser does not redistribute game masters or use internet quest names as binary evidence. Generated catalog files are private and ignored.

References for implementation:

- [FallrimTools QUST reader](https://github.com/mdfairch/FallrimTools/blob/main/src/main/java/resaver/ess/ChangeFormQust.java)
- [FallrimTools QUST change flags](https://github.com/mdfairch/FallrimTools/blob/main/src/main/java/resaver/ess/ChangeFlagConstantsQust.java)
- [FallrimTools RefID](https://github.com/mdfairch/FallrimTools/blob/main/src/main/java/resaver/ess/RefID.java)
- [FallrimTools VSVal](https://github.com/mdfairch/FallrimTools/blob/main/src/main/java/resaver/ess/VSVal.java)
- [xEdit TES5 save definitions](https://github.com/TES5Edit/TES5Edit/blob/dev-4.1.6/Core/wbDefinitionsTES5Saves.pas)
- [CommonLibSSE-NG quest flags](https://github.com/CharmedBaryon/CommonLibSSE-NG/blob/main/include/RE/T/TESQuest.h)
- [CommonLibSSE-NG objective states](https://github.com/CharmedBaryon/CommonLibSSE-NG/blob/main/include/RE/Q/QuestObjectiveStates.h)

Consequential Daedric rules are intentionally narrow:

| Quest | Executed evidence tested | Interpretation |
| --- | --- | --- |
| DA03 | 155 without 200 | Masque reward forfeited |
| DA07 | 150 or 200 without 100 | Razor reward forfeited; 200 is not generic success |
| DA11 | 250 or 500 without 100 | Namira reward route failed |
| DA16 | Completed, including final stage 200 | Ambiguous; final stage does not distinguish Skull awarded/destroyed |

Sources: [A Daedra’s Best Friend](https://elderscrolls.fandom.com/wiki/A_Daedra%27s_Best_Friend), [Pieces of the Past](https://elderscrolls.fandom.com/wiki/Pieces_of_the_Past), [The Taste of Death](https://elderscrolls.fandom.com/wiki/The_Taste_of_Death), [Waking Nightmare](https://elderscrolls.fandom.com/wiki/Waking_Nightmare).

Other reward failures, NPC deaths and quest-script paths are not exhaustively detected. The three completed DA09/DA14/DA15 routes support likely rewards; they are not presented as a verified Oblivion Walker counter. The UI labels achievement connections rather than claiming Steam unlocks.
