from parsing import results, sections, attach_sections
from stats import competitors, schools, tournaments, judges, h2h, elo
import stats.depthchart as dpt
from reports.timing import Stages, STAGE_NAMES


def update_4n6():
    stages = Stages(STAGE_NAMES)

    #### RESULTS
    with stages.stage('Parsing results...'):
        results_by_entry = results.parse_raw_results()
    with stages.stage('Getting competitor stats...'):
        stats_by_competitor = competitors.create_stats_by_competitor(results_by_entry)
    with stages.stage('Getting school stats...'):
        schools.create_stats_by_school(results_by_entry)
    with stages.stage('Getting tournament stats...'):
        tournaments.create_stats_by_tournament(results_by_entry)

    #### PARSE SECTIONS
    with stages.stage('Parsing raw sections...'):
        sections_by_judge, sections_by_room = sections.parse_raw_sections()
    with stages.stage('Attaching sections to entries...'):
        results_by_entry = attach_sections.to_entries(results_by_entry, sections_by_room)

    #### JUDGES (Rounds, Ballots, Error scores)
    with stages.stage('Creating sections by judge...'):
        sections_by_judge = judges.create_sections_by_judge(results_by_entry,
                                                                  sections_by_judge)
    with stages.stage('Getting stats by judge...'):
        judges.create_stats_by_judge(sections_by_judge)

    #### H2Hs
    with stages.stage('Simulating head-to-heads...'):
        h2h.make_h2hs(results_by_entry)

    #### ELO
    with stages.stage('Creating elo sections by room...'):
        sections_by_room = elo.create_elo_sections_sheet(results_by_entry, sections_by_room)
    with stages.stage('Running full Elo simulations...'):
        df_elo = elo.run_elo(stats_by_competitor, sections_by_room)

    #### DEPTH CHART
    with stages.stage('Creating the depth chart...'):
        dpt.make_depth_chart(stats_by_competitor, df_elo)
    stages.save()


if __name__ == "__main__":
    update_4n6()
