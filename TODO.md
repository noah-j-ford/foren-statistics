## Bugs

## Minor
- [ ] Add `{YEAR}` to .xlsx filenames so the same file can be opened from different years without the "two workbooks with the same name can't be open at the same time" issue 
- [ ] calculate_recips_for_rounds within parsing.results is an incomplete generalization of calculate_finals_recips and calculate_prelims_recips
- [ ] pull_out_div_from_prelims is potentially never used?
- [ ] NO_OID_FLAG doesn't need to exist anymore, I'm like 99.9% sure of that
- [ ] Add a "Mc" rule in name standardization

## General
- [X] Drop unused and antiquated columns from each sheet pipeline (e.g., AvgTOCPoints)
- [ ] Revise columns included in display sheets (e.g., replace Up% with 1% in ELO.xlsx)
- [X] Cap line width at 100 characters in all files
- [X] Use two line breaks between each function definition consistently
- [ ] Continue cleaning comments/formatting in general
- [ ] Minimize cosmetic changes that don't need to be done at that stage (e.g., the ordering of columns should not be touched constantly, it only needs to be set right before output if that output even really matters)
- [X] create_container is not fully implemented

## Can Do, not Need To Do
- [ ] Expand judge stats: # of finals judged, # of rounds of each event judged, error by event

## Side Projects
- [ ] rename `experiments` to `misc` or something?
- [ ] move the Shame List code into this repo?

## Research Projects
- [ ] K_VALUE study: have I defined this as the actual best K value to use? Three weeks into season, it feels like the Elo scores are still too connected to ballot count (and finals rounds don't seem to be moving the Elos like I'd like them to be?)
- [ ] Round Size study: does MultiElo split the same K_VALUE points across rounds invariable of round size? (i.e., are there only always 50 points on the table and in a round of 7 that's split across 7 and in a round of 4 it's split across 4? Am I inversely rewarding round size and need to weight by round size?)

## Completed
- [X] The h2h headings are set at 15.00 (which is 30 pixels); that should be more like 60.00 (120 pixels) at LEAST
- [X] Win% column in ELO.xlsx is broken af again **BUG FIX**: run_pairwise_comparisons was calculating the number of times competitor j beat competitor i by subtracting the number of i's wins from the total possible ballots in that section. This was not an issue for prelims or semis (each prelim is 1 rank, each semi is always 3 ranks), but finals can be 1, 3, or 5 ranks. It was always using the number 5. So if i beat j in an Honors final, i_better_count would be 1, but then j's wins were calculated as 5 - i_better_count (4). I fixed this by just manually counting the wins for j instead of this shortcut.