workspace "Personal AI podcast" "How the podcast is built today, how it would run on Google Cloud, and why." {

    # The one source for the architecture. How to open it: docs/architecture.md
    # Everything without the tag "Planned", "Old" or "Outside" exists.

    !identifiers hierarchical
    !adrs decisions madr
    !const CODE "https://github.com/MikaSchulz/PersonalAIPodcast/blob/main"
    !const ISSUES "https://github.com/MikaSchulz/PersonalAIPodcast/issues"

    # Rules of Structurizr's own "Inspections" that do not fit here, so that new hints stand out:
    # - technology: left out on purpose, the arrows only say what flows. The boxes name the technology
    # - description: arrows between modules just mean "uses"
    # - documentation, decisions: they belong to the whole workspace, not to one of the two systems
    # - scope: the workspace holds two systems on purpose, the new podcast and the previous one
    properties {
        "structurizr.inspection.model.relationship.technology" "ignore"
        "structurizr.inspection.model.relationship.description" "ignore"
        "structurizr.inspection.model.softwaresystem.documentation" "ignore"
        "structurizr.inspection.model.softwaresystem.decisions" "ignore"
        "structurizr.inspection.workspace.scope" "ignore"
    }

    model {
        listener = person "Listener" "Orders episodes and approves the plan" {
            url "${CODE}/docs/plan.md"
        }

        claude = softwareSystem "Claude API" "Plans, searches, reads and checks. Outside" "Outside" {
            url "{workspace}/decisions#3"
        }
        sites = softwareSystem "Websites and feeds" "News and background. Outside" "Outside" {
            url "${CODE}/docs/sources.md"
        }
        voice = softwareSystem "Google voice" "Turns the script into audio. Outside. Planned for M2" "Outside,Planned" {
            url "{workspace}/decisions#4"
        }

        podcast = softwareSystem "Personal AI podcast" "Makes episodes to order. Exists up to the research" {
            program = container "Podcast program" "Plans, researches and later writes an episode" "Python 3.12" {
                url "${CODE}/main.py"

                episode = component "episode" "Runs the steps in order and asks for approval" {
                    url "${CODE}/podcast/episode.py"
                    properties {
                        "Why: decision 0016" "${CODE}/docs/decisions/0016-work-like-an-editorial-team.md"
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
                    script = component "script" "Writes the script. Planned" "" "Planned" {
                        url "${ISSUES}/8"
                    }
                    finalEdit = component "final edit" "Checks quality and facts. Planned" "" "Planned" {
                        url "{workspace}/decisions#16"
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
                    ai = component "ai" "Talks to Claude" {
                        url "${CODE}/podcast/ai.py"
                        properties {
                            "Why: decision 0003" "${CODE}/docs/decisions/0003-claude-api-with-fixed-steps.md"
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
                    store = component "episode_store" "Saves orders and results" {
                        url "${CODE}/podcast/episode_store.py"
                        properties {
                            "Why: decision 0006" "${CODE}/docs/decisions/0006-episodes-in-a-private-bucket.md"
                        }
                    }
                }
                prompting = component "prompting" "Instructions to the AI, one per step" {
                    url "${CODE}/podcast/prompting.py"
                    properties {
                        "The instructions" "${CODE}/podcast/prompts"
                    }
                }
            }
            files = container "Episode files" "Results of every step, later scripts and audio" "Files" "Storage" {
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

        daily = softwareSystem "Previous daily podcast" "One news episode a day. Old, switched off" "Old" {
            url "${CODE}/.github/workflows/daily-podcast.yml"
            properties {
                # On purpose: it works alone and is only drawn as the frame of its own diagram
                "structurizr.inspection.model.element.disconnected" "ignore"
                "structurizr.inspection.model.element.noview" "ignore"
            }
            headlines = container "Headlines" "news_fetcher. Old" "Python" "Old" {
                url "${CODE}/podcast/news_fetcher.py"
            }
            writer = container "Script" "Claude Code in the workflow, or script_writer. Old" "Python" "Old" {
                url "${CODE}/podcast/script_writer.py"
            }
            speaker = container "Voice" "tts, with Google's voice. Old" "Python" "Old" {
                url "${CODE}/podcast/tts.py"
            }
            upload = container "Upload" "drive_uploader, to Google Drive. Old" "Python" "Old" {
                url "${CODE}/podcast/drive_uploader.py"
            }
            headlines -> writer "topics"
            writer -> speaker "script"
            speaker -> upload "MP3"
        }

        # Who uses whom inside the program. tests/test_architecture.py compares this with the imports.
        listener -> podcast.program.episode "order, approval"
        podcast.program.episode -> podcast.program.order
        podcast.program.episode -> podcast.program.planning
        podcast.program.episode -> podcast.program.research
        podcast.program.episode -> podcast.program.material
        podcast.program.episode -> podcast.program.steps
        podcast.program.episode -> podcast.program.costs
        podcast.program.episode -> podcast.program.optout
        podcast.program.episode -> podcast.program.ai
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
        podcast.program.steps -> podcast.program.store
        podcast.program.costs -> podcast.program.store
        podcast.program.optout -> podcast.program.web
        podcast.program.feeds -> podcast.program.web
        podcast.program.ai -> podcast.program.costs "every call"

        # Relationships that leave the program
        podcast.program.ai -> claude "steps of an episode"
        podcast.program.web -> sites "feeds, opt-outs"
        claude -> sites "searches, reads articles"
        podcast.program.store -> podcast.files "every step"
        podcast.program.episode -> podcast.program.script "" "" "Planned"
        podcast.program.script -> podcast.program.finalEdit "script" "" "Planned"
        podcast.program.finalEdit -> podcast.program.script "weak passages, once" "" "Planned"
        podcast.program.finalEdit -> podcast.program.research "a missing fact" "" "Planned"
        podcast.program -> voice "script" "" "Planned"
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
                deploymentNode "Terminal" "Sign-in to Claude: browser, with ant" "Python 3.12" {
                    url "{workspace}/decisions#14"
                    containerInstance podcast.program
                }
                deploymentNode "Folder private/" "Ignored by Git" "Folder" {
                    containerInstance podcast.files
                }
            }
            deploymentNode "Outside" "Run by someone else" "Internet" {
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

        deployment podcast "Planned, on Google Cloud" "PlannedCloud" "Decision 22. Except for the systems outside, nothing of it exists yet" {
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
            include podcast.program.episode podcast.program.order podcast.program.planning podcast.program.research podcast.program.material podcast.program.script podcast.program.finalEdit podcast.program.ai podcast.program.feeds podcast.program.prompting
            exclude "podcast.program.episode -> podcast.program.ai"
            exclude "podcast.program.material -> podcast.program.planning"
            autoLayout tb 200 100
        }

        component podcast.program "Safeguards" "What keeps costs, sites and results safe. Not every user of a rule is drawn" {
            title "4 Inside the program: the safeguards"
            include podcast.program.episode podcast.program.research podcast.program.steps podcast.program.costs podcast.program.optout podcast.program.ai podcast.program.web podcast.program.store claude sites podcast.files
            exclude "podcast.program.episode -> podcast.program.ai"
            exclude "podcast.program.episode -> podcast.program.store"
            exclude "podcast.program.episode -> podcast.program.costs"
            exclude "podcast.program.episode -> podcast.program.optout"
            autoLayout tb 200 100
        }

        dynamic podcast.program "Episode" "From the order to the script, in this order" {
            title "5 How an episode is made"
            listener -> podcast.program.episode "gives the order"
            podcast.program.episode -> podcast.program.planning "makes the plan, the listener approves it"
            podcast.program.episode -> podcast.program.research "searches, chooses, reads"
            podcast.program.episode -> podcast.program.material "checks, twice back to 3 at most"
            podcast.program.episode -> podcast.program.script "writes the script (planned)"
            podcast.program.script -> podcast.program.finalEdit "has it checked (planned)"
            autoLayout lr 400 100
        }

        container daily "Old" "Switched off. The voice is needed again in M2" {
            title "8 The previous daily podcast"
            include *
            autoLayout lr 200 150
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
            element "Old" {
                background #6b7280
                stroke #4b5563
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
