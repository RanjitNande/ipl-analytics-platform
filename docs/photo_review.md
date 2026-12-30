# Player photo coverage

Count each roster ID once per group. The groups overlap. A linked profile has a verified Wikidata identity. A portrait also needs a licence and visual approval.

Use the [offline commands](commands.md#player-portraits-offline) to check the private backlog. See the [final audit](archive/photo_review.md) for rejected files, rights, test results and remaining leads.

## Phase 3D.2 portrait expansion

**Conditional pass.** Four more players have licensed jersey portraits. The current gallery covers 29 of 14,137 roster players (0.205%). Keep neutral placeholders for the other 14,108.

| Player and Commons record | Creator | Pixels |
| --- | --- | --- |
| [Ellyse Perry](https://commons.wikimedia.org/?curid=64002791) | Bahnfrend | 960 × 1,198 |
| [Fahima Khatun](https://commons.wikimedia.org/?curid=70091294) | Nurunnaby Chowdhury (Hasive) | 960 × 1,277 |
| [Rumana Ahmed](https://commons.wikimedia.org/?curid=70091325) | Nurunnaby Chowdhury (Hasive) | 960 × 1,268 |
| [Mohammed Siraj](https://commons.wikimedia.org/?curid=109317937) | Anand Anil | 960 × 1,279 |

All four use [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). Keep credits, source links and the same licence on the resized 3:4 views. Siraj’s [parent file](https://commons.wikimedia.org/?curid=67132794) has the same credit and licence. Its caption and date differ by one day.

We matched Register IDs to Wikidata and checked the Commons category, caption, licence revision and exact bytes. Visual review confirmed a clear face and cricket jersey. Official media-day status is unknown.

The cached search covered 892 categories. Its 7,021 hits included 911 repeats across searches. Of 4,161 new image titles, 1,500 received detailed checks. Among 79 candidates, four passed, 69 failed visual review and six failed decoding. Keep all 75 exclusions. The remaining titles are leads only.

Run `.conda/cricintel/bin/python -I scripts/photo_review.py --jerseys` offline. Open `data/reports/players/jerseys.html` for portraits and credits. Add `--build` only to recreate missing derived files from verified private inputs. Keep the older reports unchanged. Filter earlier queues against the current missing IDs before any approved refresh.

## Observed coverage

| Scope | Matches | Roster IDs | Linked profiles | Approved portraits |
| --- | ---: | ---: | ---: | ---: |
| All | 23,661 | 14,137 | 7,320 (51.779%) | 29 (0.205%) |
| Indian domestic outside leagues · Syed Mushtaq Ali Trophy | 828 | 1,785 | 1,284 (71.933%) | 8 (0.448%) |
| International | 11,020 | 9,433 | 4,114 (43.613%) | 16 (0.170%) |
| Franchise and league competitions | 5,134 | 3,023 | 2,631 (87.033%) | 12 (0.397%) |
| Women's cricket | 4,816 | 3,558 | 1,292 (36.313%) | 7 (0.197%) |
| Associate sides | 5,519 | 7,033 | 1,903 (27.058%) | 5 (0.071%) |
| Indian competitions including leagues | 2,172 | 2,407 | 1,857 (77.150%) | 14 (0.582%) |
| Indian women's competitions including leagues | 101 | 161 | 129 (80.124%) | 3 (1.863%) |
| Women's Premier League | 88 | 136 | 108 (79.412%) | 2 (1.471%) |
| Women's T20 Challenge including the standalone match | 13 | 71 | 64 (90.141%) | 2 (2.817%) |

**Missing competition evidence.** No identified Ranji Trophy, Duleep Trophy, Irani Cup or Irani Trophy, Vijay Hazare Trophy or Indian women's non-league domestic matches in this snapshot. That includes the senior women's one-day and T20 trophies.

Player populations and coverage rates for these events remain unknown. A photo caption referring to a tournament cannot supply a roster.

Count each Register ID once within each row, using observed rosters after excluding disputed assignments. Rows overlap. Both percentages use the row's roster denominator. A linked profile requires the existing verified Register–Wikidata join.

The women's row uses cricket category. Indian competitions include overseas participants. The franchise row follows the existing `leagues` classification, including the Challenge and The Hundred.

International includes provider-numbered, non-official and unknown status, with separate counts in the private report. These are coverage observations only. Preserve all [analytical holds](archive/phase3c3_acceptance.md).

Associate coverage uses the represented side in international matches. For mixed sides, use the verified match registry to exclude opponents.

The fixed comparison uses observed team labels checked against the ICC directories for [Africa](https://www.icc-cricket.com/about/members/africa), [Americas](https://www.icc-cricket.com/about/members/americas), [Asia](https://www.icc-cricket.com/about/members/asia), [East Asia-Pacific](https://www.icc-cricket.com/about/members/pacific) and [Europe](https://www.icc-cricket.com/about/members/europe), plus [Timor-Leste and Zambia](https://www.icc-cricket.com/media-releases/outcomes-after-icc-annual-conference-in-singapore).

Retain provider spellings including Swaziland and Eswatini for the same member. Exclude composite XIs and Barbados. This comparison does not reconstruct membership on each match date.
