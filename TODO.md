## Bugs
- [ ] Win% column in ELO.xlsx is broken af again

## Minor
- [ ] Add `{YEAR}` to .xlsx filenames so the same file can be opened from different years without the "two workbooks with the same name can't be open at the same time" issue 
- [ ] calculate_recips_for_rounds within parsing.results is an incomplete generalization of calculate_finals_recips and calculate_prelims_recips
- [ ] pull_out_div_from_prelims is potentially never used?

## General
- [ ] Drop unused and antiquated columns from each sheet pipeline (e.g., AvgTOCPoints)
- [ ] Revise columns included in display sheets (e.g., replace Up% with 1% in ELO.xlsx)
- [ ] Cap line width at 100 characters in all files
- [ ] Use two line breaks between each function definition consistently
- [ ] Continue cleaning comments/formatting in general
- [ ] Minimize cosmetic changes that don't need to be done at that stage (e.g., the ordering of columns should not be touched constantly, it only needs to be set right before output if that output even really matters)
- [ ] create_container is not fully implemented

## Side Projects
- [ ] rename `experiments` to `misc` or something?
- [ ] move the Shame List code into this repo?

## Research Projects
- [ ] K_VALUE study: have I defined this as the actual best K value to use? Three weeks into season, it feels like the Elo scores are still too connected to ballot count (and finals rounds don't seem to be moving the Elos like I'd like them to be?)

## Completed
- [X] The h2h headings are set at 15.00 (which is 30 pixels); that should be more like 60.00 (120 pixels) at LEAST
