workspace "Personal AI podcast" "How the podcast is built today, how it would run on Google Cloud, and why." {

    # The one source for the architecture. How to open it: docs/architecture.md
    # Everything without the tag "Planned" or "Outside" exists.

    !identifiers hierarchical
    !adrs decisions madr
    !const CODE "https://github.com/MikaSchulz/PersonalAIPodcast/blob/main"

    # Rules of Structurizr's own "Inspections" that do not fit here, so that new hints stand out:
    # - technology: left out on purpose, the arrows only say what flows. The boxes name the technology
    # - description: arrows between modules just mean "uses"
    # - documentation, decisions: they belong to the whole workspace, not to the system
    properties {
        "structurizr.inspection.model.relationship.technology" "ignore"
        "structurizr.inspection.model.relationship.description" "ignore"
        "structurizr.inspection.model.softwaresystem.documentation" "ignore"
        "structurizr.inspection.model.softwaresystem.decisions" "ignore"
    }

    configuration {
        scope softwaresystem
    }

    model {
        listener = person "Listener" "Orders episodes and approves the plan" {
            url "${CODE}/docs/plan.md"
        }

        claude = softwareSystem "Claude API" "Plans, searches, reads, checks and writes. Outside" "Outside" {
            url "{workspace}/decisions#3"
        }
        claudePlan = softwareSystem "Claude Code" "Answers on the owner's Claude plan, for own tests only. Outside" "Outside" {
            url "{workspace}/decisions#28"
        }
        sites = softwareSystem "Websites and feeds" "News and background. Outside" "Outside" {
            url "${CODE}/docs/sources.md"
        }
        voice = softwareSystem "Google voice" "Turns the script into audio. Outside. Planned for M2" "Outside,Planned" {
            url "{workspace}/decisions#4"
        }

        podcast = softwareSystem "Personal AI podcast" "Makes episodes to order. Exists up to the checked script" {
            program = container "Podcast program" "Plans, researches and writes an episode" "Python 3.12" {
                url "${CODE}/main.py"

                episode = component "episode" "Runs the steps in order and asks for approval" {
                    url "${CODE}/podcast/episode.py"
                    properties {
                        "Why: decision 0016" "${CODE}/docs/decisions/0016-work-like-an-editorial-team.md"
                    }
                }
                setupCheck = component "setup_check" "Tests files, writing guide and sign-in, for free" {
                    url "${CODE}/podcast/setup_check.py"
                    properties {
                        "Why: decision 0036" "${CODE}/docs/decisions/0036-google-cloud-set-up-with-terraform.md"
                    }
                }
                group "Steps of an episode" {
                    order = component "order" "Reads and checks the wish" {
                        url "${CODE}/podcast/order.py"
                        properties {
                            "Why: decision 0011" "${CODE}/docs/decisions/0011-free-wish-fixed-order.md"
                        }
                    }
                    planning = component "planning" "Question, points and searches" {
                        url "${CODE}/podcast/planning.py"
                        properties {
                            "Why: decision 0016" "${CODE}/docs/decisions/0016-work-like-an-editorial-team.md"
                        }
                    }
                    research = component "research" "Searches, chooses and reads pages" {
                        url "${CODE}/podcast/research.py"
                        properties {
                            "Why: decision 0018" "${CODE}/docs/decisions/0018-cheaper-model-searches.md"
                        }
                    }
                    material = component "material" "Collects claims, finds gaps, makes the dossier" {
                        url "${CODE}/podcast/material.py"
                        properties {
                            "Why: decision 0008" "${CODE}/docs/decisions/0008-structured-knowledge-rag-later.md"
                        }
                    }
                    storyboard = component "storyboard" "Decides angle, order and one idea per section before anyone writes" {
                        url "${CODE}/podcast/storyboard.py"
                        properties {
                            "Why: decision 0030" "${CODE}/docs/decisions/0030-storyboard-first-checker-marks-writer-repairs.md"
                            "Why: decision 0029" "${CODE}/docs/decisions/0029-overviews-go-deep-on-a-few-stories.md"
                        }
                    }
                    script = component "script" "Writes the script from the storyboard, repairs what was marked" {
                        url "${CODE}/podcast/script.py"
                        properties {
                            "Why: decision 0030" "${CODE}/docs/decisions/0030-storyboard-first-checker-marks-writer-repairs.md"
                            "What makes a good episode" "${CODE}/docs/quality.md"
                        }
                    }
                    pieces = component "pieces" "An episode made of short pieces: picks the stories and has each planned, checked and written with the orders of the listener's writing guide" {
                        url "${CODE}/podcast/pieces.py"
                    }
                    facts = component "facts" "The fact sheet of a story: every fact once with all its sources, contradictions and gaps" {
                        url "${CODE}/podcast/facts.py"
                    }
                    rules = component "rules" "Picks the rules of the writing guide that hold for a step and the listener's values, without AI" {
                        url "${CODE}/podcast/rules.py"
                    }
                    measure = component "measure" "Counts words per sentence, numbers and speaking time of a piece and reports what stands out, without AI" {
                        url "${CODE}/podcast/measure.py"
                    }
                    styles = component "styles" "How an episode is told: reads the listener's own style files from a private folder, otherwise a plain style" {
                        url "${CODE}/podcast/styles.py"
                        properties {
                            "Why: decision 0030" "${CODE}/docs/decisions/0030-storyboard-first-checker-marks-writer-repairs.md"
                        }
                    }
                    finalEdit = component "final_edit" "Marks what the material does not back, gives advice" {
                        url "${CODE}/podcast/final_edit.py"
                        properties {
                            "Why: decision 0030" "${CODE}/docs/decisions/0030-storyboard-first-checker-marks-writer-repairs.md"
                            "What makes a good episode" "${CODE}/docs/quality.md"
                        }
                    }
                }
                group "Rules" {
                    steps = component "steps" "Never repeats a step that is saved" {
                        url "${CODE}/podcast/steps.py"
                        properties {
                            "Why: decision 0023" "${CODE}/docs/decisions/0023-one-program-with-saved-steps.md"
                        }
                    }
                    costs = component "costs" "Estimates, measures and stops at the limit" {
                        url "${CODE}/podcast/costs.py"
                        properties {
                            "Why: decision 0012" "${CODE}/docs/decisions/0012-stronger-model-where-it-counts.md"
                        }
                    }
                    optout = component "optout" "May we read this site?" {
                        url "${CODE}/podcast/optout.py"
                        properties {
                            "Why: decision 0009" "${CODE}/docs/decisions/0009-guardrails-for-stored-data.md"
                        }
                    }
                }
                group "Replaceable connections" {
                    ai = component "ai" "What the steps expect from an AI, whoever provides it" {
                        url "${CODE}/podcast/ai.py"
                        properties {
                            "Why: decision 0028" "${CODE}/docs/decisions/0028-ai-access-behind-a-port.md"
                        }
                    }
                    claudeApi = component "claude_api" "Asks Claude through the API, for real episodes" {
                        url "${CODE}/podcast/claude_api.py"
                        properties {
                            "Why: decision 0003" "${CODE}/docs/decisions/0003-claude-api-with-fixed-steps.md"
                        }
                    }
                    claudeCode = component "claude_code" "Asks Claude Code on the owner's plan, for own tests" {
                        url "${CODE}/podcast/claude_code.py"
                        properties {
                            "Why: decision 0028" "${CODE}/docs/decisions/0028-ai-access-behind-a-port.md"
                        }
                    }
                    feeds = component "feeds" "Reads headlines" {
                        url "${CODE}/podcast/feeds.py"
                        properties {
                            "Which sites" "${CODE}/docs/sources.md"
                        }
                    }
                    web = component "web" "Fetches pages safely" {
                        url "${CODE}/podcast/web.py"
                        properties {
                            "Which sites" "${CODE}/docs/sources.md"
                        }
                    }
                    speaker = component "tts" "Turns the script into audio. Planned for M2, the code is there but not connected" "" "Planned" {
                        url "${CODE}/podcast/tts.py"
                        properties {
                            "Why: decision 0004" "${CODE}/docs/decisions/0004-keep-current-google-voice.md"
                        }
                    }
                    store = component "episode_store" "Saves orders and results" {
                        url "${CODE}/podcast/episode_store.py"
                        properties {
                            "Why: decision 0006" "${CODE}/docs/decisions/0006-episodes-in-a-private-bucket.md"
                        }
                    }
                }
                storage = component "storage" "Folder or bucket? One variable decides" {
                    url "${CODE}/podcast/storage.py"
                    properties {
                        "Why: decision 0022" "${CODE}/docs/decisions/0022-episodes-as-cloud-run-jobs.md"
                    }
                }
                googleCloud = component "google_cloud" "Google's bucket and database" {
                    url "${CODE}/podcast/google_cloud.py"
                    properties {
                        "Why: decision 0036" "${CODE}/docs/decisions/0036-google-cloud-set-up-with-terraform.md"
                    }
                }
                guide = component "guide" "Reads the listener's own writing guide" {
                    url "${CODE}/podcast/guide.py"
                    properties {
                        "Why: decision 0036" "${CODE}/docs/decisions/0036-google-cloud-set-up-with-terraform.md"
                    }
                }
                prompting = component "prompting" "Instructions to the AI, one per step" {
                    url "${CODE}/podcast/prompting.py"
                    properties {
                        "The instructions" "${CODE}/podcast/prompts"
                    }
                }
            }
            files = container "Episode files" "Results of every step, later audio" "Files" "Storage" {
                url "{workspace}/decisions#6"
            }
            database = container "Database" "Orders, profile, series, claims, listening history. Planned for M3" "Firestore" "Storage,Planned" {
                url "{workspace}/decisions#15"
            }
            app = container "Web app" "Order, plan and player. Planned for M4" "FastAPI, React" "Planned" {
                url "{workspace}/decisions#2"
            }
            phone = container "iPhone app" "The web app, packaged. Planned for M4" "Capacitor" "Planned" {
                url "{workspace}/decisions#7"
            }
        }

        # Who uses whom inside the program. tests/test_architecture.py compares this with the imports.
        listener -> podcast.program.episode "order, approval"
        podcast.program.episode -> podcast.program.order
        podcast.program.episode -> podcast.program.planning
        podcast.program.episode -> podcast.program.research
        podcast.program.episode -> podcast.program.material
        podcast.program.episode -> podcast.program.storyboard
        podcast.program.episode -> podcast.program.script
        podcast.program.episode -> podcast.program.finalEdit
        podcast.program.episode -> podcast.program.styles
        podcast.program.episode -> podcast.program.pieces
        podcast.program.episode -> podcast.program.guide
        podcast.program.pieces -> podcast.program.guide
        podcast.program.pieces -> podcast.program.measure
        podcast.program.pieces -> podcast.program.facts
        podcast.program.pieces -> podcast.program.rules
        podcast.program.facts -> podcast.program.material
        podcast.program.facts -> podcast.program.ai
        podcast.program.facts -> podcast.program.prompting
        podcast.program.rules -> podcast.program.guide
        podcast.program.episode -> podcast.program.measure
        podcast.program.pieces -> podcast.program.material
        podcast.program.pieces -> podcast.program.script
        podcast.program.pieces -> podcast.program.storage
        podcast.program.pieces -> podcast.program.ai
        podcast.program.pieces -> podcast.program.prompting
        podcast.program.episode -> podcast.program.steps
        podcast.program.episode -> podcast.program.costs
        podcast.program.episode -> podcast.program.optout
        podcast.program.episode -> podcast.program.ai
        podcast.program.episode -> podcast.program.claudeApi "chooses"
        podcast.program.episode -> podcast.program.claudeCode "chooses, for tests"
        podcast.program.episode -> podcast.program.store
        podcast.program.planning -> podcast.program.ai
        podcast.program.planning -> podcast.program.feeds
        podcast.program.planning -> podcast.program.web
        podcast.program.planning -> podcast.program.costs
        podcast.program.planning -> podcast.program.prompting
        podcast.program.research -> podcast.program.ai
        podcast.program.research -> podcast.program.optout
        podcast.program.research -> podcast.program.material
        podcast.program.research -> podcast.program.prompting
        podcast.program.material -> podcast.program.ai
        podcast.program.material -> podcast.program.costs
        podcast.program.material -> podcast.program.optout
        podcast.program.material -> podcast.program.planning
        podcast.program.material -> podcast.program.prompting
        podcast.program.storyboard -> podcast.program.ai
        podcast.program.storyboard -> podcast.program.material
        podcast.program.storyboard -> podcast.program.planning
        podcast.program.storyboard -> podcast.program.script
        podcast.program.storyboard -> podcast.program.prompting
        podcast.program.storyboard -> podcast.program.styles
        podcast.program.script -> podcast.program.ai
        podcast.program.script -> podcast.program.material
        podcast.program.script -> podcast.program.planning
        podcast.program.script -> podcast.program.prompting
        podcast.program.script -> podcast.program.styles
        podcast.program.finalEdit -> podcast.program.ai
        podcast.program.finalEdit -> podcast.program.costs
        podcast.program.finalEdit -> podcast.program.material
        podcast.program.finalEdit -> podcast.program.script
        podcast.program.finalEdit -> podcast.program.prompting
        podcast.program.finalEdit -> podcast.program.styles
        podcast.program.steps -> podcast.program.store
        podcast.program.costs -> podcast.program.store
        podcast.program.optout -> podcast.program.web
        podcast.program.feeds -> podcast.program.web
        podcast.program.claudeApi -> podcast.program.ai "fulfils"
        podcast.program.claudeApi -> podcast.program.costs "every call"
        podcast.program.claudeCode -> podcast.program.ai "fulfils"
        podcast.program.claudeCode -> podcast.program.costs "every call"

        podcast.program.store -> podcast.program.storage
        podcast.program.order -> podcast.program.storage
        podcast.program.guide -> podcast.program.storage
        podcast.program.guide -> podcast.program.googleCloud "in the cloud"
        podcast.program.storage -> podcast.program.googleCloud "in the cloud"
        podcast.program.googleCloud -> podcast.program.storage "fulfils"
        podcast.program.setupCheck -> podcast.program.storage
        podcast.program.setupCheck -> podcast.program.guide
        podcast.program.setupCheck -> podcast.program.order
        podcast.program.setupCheck -> podcast.program.ai
        podcast.program.setupCheck -> podcast.program.claudeApi "sign-in only"

        # Relationships that leave the program
        podcast.program.claudeApi -> claude "steps of an episode"
        podcast.program.claudeCode -> claudePlan "steps without web access"
        podcast.program.web -> sites "feeds, opt-outs"
        claude -> sites "searches, reads articles"
        podcast.program.storage -> podcast.files "every step"
        podcast.program.finalEdit -> podcast.program.research "a missing fact" "" "Planned"
        podcast.program.episode -> podcast.program.speaker "" "" "Planned"
        podcast.program.speaker -> voice "script" "" "Planned"
        podcast.program -> podcast.database "earlier claims" "" "Planned"
        listener -> podcast.phone "orders, approves, listens" "" "Planned"
        podcast.phone -> podcast.app "after sign-in" "" "Planned"
        podcast.app -> podcast.program "starts after approval" "" "Planned"
        podcast.app -> podcast.database "orders, series" "" "Planned"
        podcast.app -> podcast.files "plays" "" "Planned"
        podcast.app -> claude "makes the plan" "" "Planned"

        mac = deploymentEnvironment "Now, on the Mac" {
            deploymentNode "Owner's Mac" "For trying out changes. New version: git pull" "macOS" {
                url "{workspace}/decisions#13"
                deploymentNode "Terminal" "Sign-in to Claude: browser, with ant. For tests on the plan: Claude Code" "Python 3.12" {
                    url "{workspace}/decisions#14"
                    containerInstance podcast.program
                }
                deploymentNode "Folder private/" "Ignored by Git" "Folder" {
                    containerInstance podcast.files
                }
            }
            deploymentNode "Outside" "Run by someone else" "Internet" {
                softwareSystemInstance claudePlan
                softwareSystemInstance claude
                softwareSystemInstance sites
            }
        }

        cloud = deploymentEnvironment "Planned, on Google Cloud" {
            deploymentNode "Google Cloud" "For the real episodes. New version: automatic after a merge. Planned" "europe-west1" "Planned" {
                url "{workspace}/decisions#22"
                deploymentNode "Cloud Run job" "Sign-in to Claude: Google identity. Planned" "Container" "Planned" {
                    url "{workspace}/decisions#22"
                    containerInstance podcast.program "" "Planned"
                }
                deploymentNode "Private bucket" "Planned" "Cloud Storage" "Planned" {
                    url "{workspace}/decisions#6"
                    containerInstance podcast.files "" "Planned"
                }
            }
            deploymentNode "Outside" "Run by someone else" "Internet" {
                softwareSystemInstance claude
                softwareSystemInstance sites
            }
        }
    }

    views {
        systemContext podcast "Context" "Who and what the podcast works with. Double-click a box to go deeper" {
            title "1 Context"
            include *
            default
            autoLayout tb 200 150
        }

        deployment podcast "Now, on the Mac" "Mac" "Where it runs today. Compare with 7: same parts, other places" {
            title "6 On the Mac, today"
            include *
            autoLayout tb 200 150
        }

        deployment podcast "Planned, on Google Cloud" "PlannedCloud" "Decision 22. Except for the systems outside, nothing of it has run yet" {
            title "7 On Google Cloud, planned"
            include *
            autoLayout tb 200 150
        }

        container podcast "Parts" "Everything together, with the app and the database that come later" {
            title "2 All parts, today and later"
            include *
            autoLayout tb 200 150
        }

        component podcast.program "Program" "The steps of an episode and their connections. The safeguards have their own diagram" {
            title "3 Inside the program: the steps"
            include podcast.program.episode podcast.program.order podcast.program.planning podcast.program.research podcast.program.material podcast.program.storyboard podcast.program.script podcast.program.pieces podcast.program.facts podcast.program.rules podcast.program.measure podcast.program.styles podcast.program.finalEdit podcast.program.ai podcast.program.claudeApi podcast.program.claudeCode podcast.program.feeds podcast.program.prompting podcast.program.speaker
            exclude "podcast.program.episode -> podcast.program.ai"
            exclude "podcast.program.material -> podcast.program.planning"
            exclude "podcast.program.script -> podcast.program.planning"
            exclude "podcast.program.episode -> podcast.program.styles"
            exclude "podcast.program.storyboard -> podcast.program.planning"
            exclude "podcast.program.storyboard -> podcast.program.material"
            autoLayout tb 200 100
        }

        component podcast.program "Safeguards" "What keeps costs, sites and results safe. Not every user of a rule is drawn" {
            title "4 Inside the program: the safeguards"
            include podcast.program.episode podcast.program.research podcast.program.steps podcast.program.costs podcast.program.optout podcast.program.claudeApi podcast.program.claudeCode podcast.program.web podcast.program.store podcast.program.storage claude claudePlan sites podcast.files
            exclude "podcast.program.episode -> podcast.program.claudeApi"
            exclude "podcast.program.episode -> podcast.program.claudeCode"
            exclude "podcast.program.episode -> podcast.program.store"
            exclude "podcast.program.episode -> podcast.program.costs"
            exclude "podcast.program.episode -> podcast.program.optout"
            autoLayout tb 200 100
        }

        component podcast.program "Storage" "The same program on the Mac and on Google Cloud. Only the place of the files differs" {
            title "8 Inside the program: files and setup"
            include podcast.program.episode podcast.program.order podcast.program.store podcast.program.storage podcast.program.googleCloud podcast.program.guide podcast.program.setupCheck podcast.program.claudeApi podcast.files
            autoLayout tb 200 100
        }

        dynamic podcast.program "Episode" "From the order to the script, in this order" {
            title "5 How an episode is made"
            listener -> podcast.program.episode "gives the order"
            podcast.program.episode -> podcast.program.planning "makes the plan, the listener approves it"
            podcast.program.episode -> podcast.program.research "searches, chooses, reads"
            podcast.program.episode -> podcast.program.material "checks, once back to 3 at most"
            podcast.program.episode -> podcast.program.storyboard "decides angle, order and one idea per section"
            podcast.program.episode -> podcast.program.script "writes the script"
            podcast.program.episode -> podcast.program.finalEdit "marks unsupported statements, gives advice"
            podcast.program.episode -> podcast.program.script "repairs what was marked, once"
            podcast.program.episode -> podcast.program.finalEdit "compares the repaired sections, cuts what is still unsupported"
            autoLayout lr 400 100
        }

        styles {
            element "Element" {
                background #1158a7
                color #ffffff
                stroke #0b3a6b
                shape RoundedBox
            }
            element "Person" {
                background #0b3a6b
                shape Person
            }
            element "Storage" {
                shape Cylinder
            }
            element "Planned" {
                strokeWidth 5
                border dashed
            }
            relationship "Relationship" {
                style solid
                thickness 3
            }
            relationship "Planned" {
                style dashed
            }

            # Everything on the canvas colour needs its own colours for the light and the dark view
            light {
                element "Deployment Node" {
                    background #ffffff
                    color #12263a
                    stroke #1158a7
                }
                element "Outside" {
                    background #dfe5ec
                    color #12263a
                    stroke #8a97a6
                }
                element "Planned" {
                    background #ffffff
                    color #12263a
                    stroke #1158a7
                }
                relationship "Relationship" {
                    color #444444
                }
            }
            dark {
                element "Boundary" {
                    color #e6edf5
                    stroke #7db4f0
                }
                element "Deployment Node" {
                    background #111111
                    color #e6edf5
                    stroke #7db4f0
                }
                element "Outside" {
                    background #3a4654
                    color #ffffff
                    stroke #a9b6c4
                }
                element "Planned" {
                    background #111111
                    color #e6edf5
                    stroke #7db4f0
                }
                relationship "Relationship" {
                    color #c8d2dc
                }
            }
        }
    }
}
