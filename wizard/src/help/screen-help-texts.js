// Made by docs/user/render.py from docs/user/help/*.md: do not edit; run
// `make -C docs/user render`. For each help id: title, screens (its screen keys),
// blocks ({p: [runs]} or {ul: [[runs], ...]}, a run being {text} or {bold}, drawn as
// text), link ({text, href}) and source (the SHA-256 of its Markdown).
export const SCREEN_HELP_TEXTS = Object.freeze({
  "advanced-settings": {
    "title": "Advanced settings",
    "screens": [
      "advanced"
    ],
    "blocks": [
      {
        "p": [
          {
            "text": "Here you change any slicing setting PenguinSlicer offers, under the names, sections and explanations Orca Slicer uses."
          }
        ]
      },
      {
        "ul": [
          [
            {
              "text": "Pick a tab: "
            },
            {
              "bold": "Print settings"
            },
            {
              "text": ", or "
            },
            {
              "bold": "Filament"
            },
            {
              "text": " for values such as temperatures."
            }
          ],
          [
            {
              "text": "Type or choose a value. A changed setting gets a tinted background, a bar and a dot. Press "
            },
            {
              "bold": "Reset"
            },
            {
              "text": " under it to put it back."
            }
          ],
          [
            {
              "text": "Press "
            },
            {
              "bold": "Save as profile"
            },
            {
              "text": " to keep these changes as a profile in the configuration your printer belongs to."
            }
          ],
          [
            {
              "text": "Press "
            },
            {
              "bold": "Back to Settings"
            },
            {
              "text": " when you are done. Escape does not close this view."
            }
          ]
        ]
      },
      {
        "p": [
          {
            "text": "To read Orca Slicer's explanation of a setting, point at its name. A value the setting cannot take is refused where you type it, with the range it takes. Changing the filament or the profile on the Settings step clears every change. "
          },
          {
            "bold": "Reset all"
          },
          {
            "text": " clears them here."
          }
        ]
      }
    ],
    "link": {
      "text": "Read more: Advanced settings, and every setting you can change",
      "href": "/docs/advanced-settings"
    },
    "source": "7f6edeaa6e7a0b13f4918353aa1db66dc48745d0000e86c4b8ec2a546a44ea01"
  },
  "config-add-download": {
    "title": "Add a printer type for download",
    "screens": [
      "config:printers/add_download"
    ],
    "blocks": [
      {
        "p": [
          {
            "text": "Here you add a printer type that PenguinSlicer slices for without sending to it. A printer type is a printer model as PenguinSlicer slices for it, listed with one of its nozzles. Use this for a printer PenguinSlicer cannot send to yet, such as a P2S, or one with no printer connector."
          }
        ]
      },
      {
        "ul": [
          [
            {
              "text": "Choose the "
            },
            {
              "bold": "Model"
            },
            {
              "text": "."
            }
          ],
          [
            {
              "text": "Choose the "
            },
            {
              "bold": "Nozzle"
            },
            {
              "text": " size, and the "
            },
            {
              "bold": "Flow"
            },
            {
              "text": " where that size comes in both Standard and High Flow."
            }
          ],
          [
            {
              "text": "Press "
            },
            {
              "bold": "Add"
            },
            {
              "text": "."
            }
          ]
        ]
      },
      {
        "p": [
          {
            "text": "The printer type then appears in the Printer menu of the Settings step, marked For download, and on the Send step you download the sliced file for it. Each model can be listed once. Printers with two nozzles, such as the H2D, are not offered."
          }
        ]
      }
    ],
    "link": {
      "text": "Read more: Printers, printer connectors and nozzles in the configuration area",
      "href": "/docs/printers-section#for-download"
    },
    "source": "ef6be31ef02331979a46eec69fed4a087144ed0b2f72de41027a7547ee71253b"
  },
  "config-add-filament": {
    "title": "Add a filament",
    "screens": [
      "config:add_filament/search"
    ],
    "blocks": [
      {
        "p": [
          {
            "text": "Here you add filaments from PenguinSlicer's catalog to the configuration named in the bar."
          }
        ]
      },
      {
        "ul": [
          [
            {
              "text": "Type in "
            },
            {
              "bold": "Search by name, brand or material"
            },
            {
              "text": ", or narrow the list with the "
            },
            {
              "bold": "Brand"
            },
            {
              "text": ", "
            },
            {
              "bold": "Material"
            },
            {
              "text": " and "
            },
            {
              "bold": "Printer"
            },
            {
              "text": " menus. Printer starts on your own printers."
            }
          ],
          [
            {
              "text": "Tick each filament you want. A tick stays while a search hides its row."
            }
          ],
          [
            {
              "text": "Press "
            },
            {
              "bold": "Add"
            },
            {
              "text": "."
            }
          ]
        ]
      },
      {
        "p": [
          {
            "text": "Each new filament gets one profile, Standard, with Orca Slicer's values and Medium layers. You can add a catalog filament you already have: the copy gets a number after its name, such as Generic PETG 2. A row that says it is not for one of your printers cannot be printed on that printer. The configuration holds at most 20 filaments."
          }
        ]
      }
    ],
    "link": {
      "text": "Read more: Add a filament and make your own profile",
      "href": "/docs/filaments-and-profiles#add-a-filament"
    },
    "source": "41b075ca9a39eb0e9d8b3ebc65f9285e02f797705e25faf803fc27050a39939b"
  },
  "config-add-printer": {
    "title": "Add a printer",
    "screens": [
      "config:printers/add"
    ],
    "blocks": [
      {
        "p": [
          {
            "text": "Here you add a printer to the configuration named in the bar."
          }
        ]
      },
      {
        "ul": [
          [
            {
              "text": "Under "
            },
            {
              "bold": "Kind of printer"
            },
            {
              "text": ", choose Bambu Lab, or Prusa and its "
            },
            {
              "bold": "Model"
            },
            {
              "text": ". Then type a "
            },
            {
              "bold": "Name"
            },
            {
              "text": "."
            }
          ],
          [
            {
              "text": "Bambu Lab: turn on LAN Only Mode and Developer Mode on the printer's touchscreen, then type the "
            },
            {
              "bold": "Serial number"
            },
            {
              "text": ", "
            },
            {
              "bold": "IP address"
            },
            {
              "text": " and "
            },
            {
              "bold": "Access code"
            },
            {
              "text": " it shows."
            }
          ],
          [
            {
              "text": "Prusa: type the "
            },
            {
              "bold": "IP address"
            },
            {
              "text": " its screen shows, and the "
            },
            {
              "bold": "Username"
            },
            {
              "text": " and "
            },
            {
              "bold": "Password"
            },
            {
              "text": " of its PrusaLink. All but the MK3S+ show them under Settings, Network, PrusaLink."
            }
          ],
          [
            {
              "text": "Press "
            },
            {
              "bold": "Add printer"
            },
            {
              "text": "."
            }
          ]
        ]
      },
      {
        "p": [
          {
            "text": "The printer connector then connects to the printer, which can take a while. A line says when the printer is added, or what went wrong and what to check. An older printer connector may need a restart before it can add a Prusa. PenguinSlicer cannot send to a P2S yet."
          }
        ]
      }
    ],
    "link": {
      "text": "Read more: Set up a printer",
      "href": "/docs/set-up-a-printer#add-the-printer"
    },
    "source": "6cb23d45f42310102b20f65b93c8a72c730d17174bdfb91270126c7c4899d31a"
  },
  "config-add-profile": {
    "title": "Add a profile",
    "screens": [
      "config:filament/add_profile"
    ],
    "blocks": [
      {
        "p": [
          {
            "text": "Here you add a profile to a filament, starting from one of the profiles it already has."
          }
        ]
      },
      {
        "ul": [
          [
            {
              "text": "Type a "
            },
            {
              "bold": "Name"
            },
            {
              "text": ", such as Strong. It has 1 to 40 characters and differs from the filament's other profiles."
            }
          ],
          [
            {
              "text": "Type "
            },
            {
              "bold": "What it is for"
            },
            {
              "text": ", such as brackets that carry a load. It shows when you point at the profile on the Settings step."
            }
          ],
          [
            {
              "text": "Choose the profile to "
            },
            {
              "bold": "Start from"
            },
            {
              "text": ". The new profile copies its layers and changes."
            }
          ],
          [
            {
              "text": "Press "
            },
            {
              "bold": "Add profile"
            },
            {
              "text": "."
            }
          ]
        ]
      },
      {
        "p": [
          {
            "text": "The new profile's screen then opens. Change its layers and settings there, and save. Everyone who uses the configuration can then choose it. Watch the first print with a new profile."
          }
        ]
      }
    ],
    "link": {
      "text": "Read more: Add a filament and make your own profile",
      "href": "/docs/filaments-and-profiles#make-a-profile"
    },
    "source": "861cb40ae2e8f2245bbd585b235e881165bccc20e08f77d6a314d2c339035e01"
  },
  "config-claude": {
    "title": "Claude",
    "screens": [
      "config:claude/connections"
    ],
    "blocks": [
      {
        "p": [
          {
            "text": "Here you connect Claude to PenguinSlicer, so that you can ask it in a chat to print, and you see and end the connections you made. They are yours alone, whichever configuration the bar names."
          }
        ]
      },
      {
        "ul": [
          [
            {
              "text": "Press "
            },
            {
              "bold": "Add to Claude"
            },
            {
              "text": ". Claude opens in a new tab with the address filled in."
            }
          ],
          [
            {
              "text": "Press "
            },
            {
              "bold": "Show a connection code"
            },
            {
              "text": " and give Claude the code in a chat. It is good for 15 minutes and one connection. Give it to nobody else."
            }
          ],
          [
            {
              "text": "Press "
            },
            {
              "bold": "End"
            },
            {
              "text": " on a connection to stop Claude at its next try. A print that is going goes on. Disconnect in Claude does not end it here."
            }
          ]
        ]
      },
      {
        "p": [
          {
            "text": "If Claude cannot send a design, allow PenguinSlicer's website in Claude's settings, as the page below describes."
          }
        ]
      }
    ],
    "link": {
      "text": "Read more: Print with Claude",
      "href": "/docs/claude#connect-claude"
    },
    "source": "e6625906d5c9718bd701dba4b352f640a174ee9c146535235cd87e0c83a1bc20"
  },
  "config-connector": {
    "title": "A printer connector",
    "screens": [
      "config:printers/connector"
    ],
    "blocks": [
      {
        "p": [
          {
            "text": "Here you rename or remove one printer connector, the small program that passes PenguinSlicer's prints to the printers on its network. The screen also shows its status and its printers."
          }
        ]
      },
      {
        "ul": [
          [
            {
              "text": "Type a new name, then press "
            },
            {
              "bold": "Save"
            },
            {
              "text": "."
            }
          ],
          [
            {
              "text": "To move it with its printers, choose another "
            },
            {
              "bold": "Configuration"
            },
            {
              "text": ", if the field is there."
            }
          ],
          [
            {
              "text": "Before you run it on another computer, follow "
            },
            {
              "bold": "Moving this printer connector to another computer"
            },
            {
              "text": "."
            }
          ],
          [
            {
              "text": "Press "
            },
            {
              "bold": "Remove this printer connector"
            },
            {
              "text": " to remove it with all its printers."
            }
          ]
        ]
      },
      {
        "p": [
          {
            "text": "Offline means PenguinSlicer has not heard from it. Check that the computer running the printer connector is on, and start the printer connector if it is not running. After a removal, delete the printer connector from that computer if it will not run again, because its files hold the printers' access codes and passwords."
          }
        ]
      }
    ],
    "link": {
      "text": "Read more: Printers, printer connectors and nozzles in the configuration area",
      "href": "/docs/printers-section#a-printer-connectors-screen"
    },
    "source": "0a38ed36f5460b7db89da45de83da238d4da701f17a11641b77235fbd0263b3d"
  },
  "config-filament": {
    "title": "A filament",
    "screens": [
      "config:filament/filament"
    ],
    "blocks": [
      {
        "p": [
          {
            "text": "Here you rename or remove one filament of the configuration named in the bar, and reach its profiles. A profile says what a print is for, how thick its layers are and which of Orca Slicer's settings it changes."
          }
        ]
      },
      {
        "ul": [
          [
            {
              "text": "Under "
            },
            {
              "bold": "This filament"
            },
            {
              "text": ", type a new "
            },
            {
              "bold": "Name"
            },
            {
              "text": ", then press "
            },
            {
              "bold": "Save"
            },
            {
              "text": "."
            }
          ],
          [
            {
              "text": "Press a profile to open it, or press "
            },
            {
              "bold": "Add a profile"
            },
            {
              "text": " to make another."
            }
          ],
          [
            {
              "text": "Press "
            },
            {
              "bold": "Remove this filament"
            },
            {
              "text": " to remove it with all its profiles, for everyone who uses the configuration."
            }
          ]
        ]
      },
      {
        "p": [
          {
            "text": ""
          },
          {
            "bold": "From PenguinSlicer's catalog"
          },
          {
            "text": " names the catalog filament it is made from. An amber line there means PenguinSlicer can no longer slice with it: add another filament and remove this one. If another user saved a change first, an amber message offers "
          },
          {
            "bold": "Save again"
          },
          {
            "text": " or "
          },
          {
            "bold": "Revert"
          },
          {
            "text": ". The configuration needs at least one filament."
          }
        ]
      }
    ],
    "link": {
      "text": "Read more: Filaments and profiles in the configuration area",
      "href": "/docs/filaments-section#a-filaments-section"
    },
    "source": "cab9e94a2e1142055164fb929d8b9da9e2ee11a1ec3dcbe87dd60c1cce217b57"
  },
  "config-history": {
    "title": "History",
    "screens": [
      "config:history/entries"
    ],
    "blocks": [
      {
        "p": [
          {
            "text": "Here you see every saved change to the configuration named in the bar, newest first, with who made it and when, and you can undo changes. PenguinSlicer keeps the newest 100 saves."
          }
        ]
      },
      {
        "ul": [
          [
            {
              "text": "Press "
            },
            {
              "bold": "Download"
            },
            {
              "text": " on an entry to save the configuration as it was after that change, as a file on this computer."
            }
          ],
          [
            {
              "text": "Press "
            },
            {
              "bold": "Put back"
            },
            {
              "text": " on an entry to return the configuration to how it was after that save. This undoes the later changes, and the History keeps them."
            }
          ],
          [
            {
              "text": "Press "
            },
            {
              "bold": "Put back from a file"
            },
            {
              "text": " to load a file you saved with Download."
            }
          ]
        ]
      },
      {
        "p": [
          {
            "text": "A Put back changes the configuration for everyone who uses it. If the file chooser does not open in Onshape's right panel, open PenguinSlicer in a browser tab and do it there."
          }
        ]
      }
    ],
    "link": {
      "text": "Read more: The configuration area and the History",
      "href": "/docs/configuration-area#the-history"
    },
    "source": "c4ef57c85854f2f3442b52c623e8c22a8b77e0288169a1c11ad6b950962d6dc3"
  },
  "config-pair": {
    "title": "Add a printer connector",
    "screens": [
      "config:printers/pair"
    ],
    "blocks": [
      {
        "p": [
          {
            "text": "Here you add a new printer connector to the configuration named in the bar. The printer connector is a small program that runs on a computer on the same network as the printer and passes PenguinSlicer's prints to it."
          }
        ]
      },
      {
        "ul": [
          [
            {
              "text": "On that computer, start the printer connector. The link "
            },
            {
              "bold": "How to run it"
            },
            {
              "text": " gives the commands."
            }
          ],
          [
            {
              "text": "Type the pairing code the printer connector shows into "
            },
            {
              "bold": "Code"
            },
            {
              "text": "."
            }
          ],
          [
            {
              "text": "Type a name in "
            },
            {
              "bold": "Name for this printer connector"
            },
            {
              "text": ", such as the room the computer is in."
            }
          ],
          [
            {
              "text": "Press "
            },
            {
              "bold": "Pair"
            },
            {
              "text": "."
            }
          ]
        ]
      },
      {
        "p": [
          {
            "text": "A green line then says the printer connector is paired, and Printers lists it. Add its printers next. Keep the printer connector running and the computer on: PenguinSlicer can reach the printer only while both are."
          }
        ]
      }
    ],
    "link": {
      "text": "Read more: Set up a printer",
      "href": "/docs/set-up-a-printer#add-the-printer-connector"
    },
    "source": "efe4c16c740cba652f2efef9796fa523b1b29b247471870aa3064531b2979b75"
  },
  "config-printer": {
    "title": "A printer",
    "screens": [
      "config:printers/printer"
    ],
    "blocks": [
      {
        "p": [
          {
            "text": "Here you change one printer's name, what PenguinSlicer connects to it with, and its nozzles. For a Bambu Lab printer that is the IP address and access code, for a Prusa the IP address, username and password. Only the printer connector keeps these, so PenguinSlicer asks it for them each time."
          }
        ]
      },
      {
        "ul": [
          [
            {
              "text": "Type a new name."
            }
          ],
          [
            {
              "text": "When one of the values has changed, press "
            },
            {
              "bold": "Change"
            },
            {
              "text": " after it and type the new one."
            }
          ],
          [
            {
              "text": "Under "
            },
            {
              "bold": "Nozzles for this printer"
            },
            {
              "text": ", list every nozzle you fit on this printer. Press "
            },
            {
              "bold": "Add a nozzle"
            },
            {
              "text": " for another."
            }
          ],
          [
            {
              "text": "Press "
            },
            {
              "bold": "Save"
            },
            {
              "text": "."
            }
          ]
        ]
      },
      {
        "p": [
          {
            "text": "While the printer connector is offline, they cannot be shown. The Nozzle menu of the Settings step offers the nozzles listed here and the one fitted now, so add each nozzle you own. "
          },
          {
            "bold": "Remove this printer"
          },
          {
            "text": " stops everyone from sending to it."
          }
        ]
      }
    ],
    "link": {
      "text": "Read more: Printers, printer connectors and nozzles in the configuration area",
      "href": "/docs/printers-section#a-printers-screen"
    },
    "source": "1dfd1cd6a1ee674b560d8c517f355d0d7e850e9c2e0683aff4bdde2d082ff65a"
  },
  "config-printers": {
    "title": "Printers",
    "screens": [
      "config:printers/list"
    ],
    "blocks": [
      {
        "p": [
          {
            "text": "Here you see the printers of the configuration named in the bar, and below them its printer connectors. A printer connector is the small program that links PenguinSlicer to the printers on its network."
          }
        ]
      },
      {
        "ul": [
          [
            {
              "text": "Press a printer connector or a printer to open its screen in PenguinSlicer."
            }
          ],
          [
            {
              "text": "Press "
            },
            {
              "bold": "Add a printer connector"
            },
            {
              "text": " to pair a new one, then add its printers."
            }
          ],
          [
            {
              "text": "Under "
            },
            {
              "bold": "For download"
            },
            {
              "text": ", add the printer types you slice for but do not send to, such as a P2S."
            }
          ]
        ]
      },
      {
        "p": [
          {
            "text": "Each printer connector's line says Online or Offline. Offline means PenguinSlicer has not heard from it. Check that the computer running the printer connector is on, and start the printer connector if it is not running. A printer PenguinSlicer cannot send to says why in amber on its line."
          }
        ]
      }
    ],
    "link": {
      "text": "Read more: Printers, printer connectors and nozzles in the configuration area",
      "href": "/docs/printers-section"
    },
    "source": "62c520a13d53ae59fd16388b97aeed9ea2c03a6152670da1e431fdd5f860bd3f"
  },
  "config-profile": {
    "title": "A profile",
    "screens": [
      "config:filament/profile"
    ],
    "blocks": [
      {
        "p": [
          {
            "text": "Here you change one profile of a filament: its name, what it is for, its layers and the settings it changes."
          }
        ]
      },
      {
        "ul": [
          [
            {
              "text": "Type the "
            },
            {
              "bold": "Name"
            },
            {
              "text": " and "
            },
            {
              "bold": "What it is for"
            },
            {
              "text": ". What it is for shows when you choose a profile."
            }
          ],
          [
            {
              "text": "Choose the "
            },
            {
              "bold": "Layers"
            },
            {
              "text": ": Thin, Medium or Thick. Thin layers give the truest outlines and take longest. Thick layers suit a quick check."
            }
          ],
          [
            {
              "text": "Press "
            },
            {
              "bold": "Edit advanced settings"
            },
            {
              "text": " to change settings, with a value for each nozzle flow where that matters. "
            },
            {
              "bold": "What it changes"
            },
            {
              "text": " lists them."
            }
          ],
          [
            {
              "text": "Press "
            },
            {
              "bold": "Save"
            },
            {
              "text": "."
            }
          ]
        ]
      },
      {
        "p": [
          {
            "text": "A setting PenguinSlicer no longer has shows in amber: press "
          },
          {
            "bold": "Drop this setting"
          },
          {
            "text": ", then save. If another user saved first, an amber message offers "
          },
          {
            "bold": "Save again"
          },
          {
            "text": " or "
          },
          {
            "bold": "Revert"
          },
          {
            "text": ". Watch the first print with a new profile."
          }
        ]
      }
    ],
    "link": {
      "text": "Read more: Filaments and profiles in the configuration area",
      "href": "/docs/filaments-section#a-profiles-screen"
    },
    "source": "fb6334d3842b805999c3e7be145cf1a029bbcff58baf47415effcc7f6db61399"
  },
  "config-profile-advanced": {
    "title": "A profile's advanced settings",
    "screens": [
      "config:filament/profile_advanced"
    ],
    "blocks": [
      {
        "p": [
          {
            "text": "Here you set which of Orca Slicer's settings the profile changes, under the names and sections Orca Slicer uses."
          }
        ]
      },
      {
        "ul": [
          [
            {
              "text": "Pick a tab: "
            },
            {
              "bold": "Print settings"
            },
            {
              "text": ", or "
            },
            {
              "bold": "Filament"
            },
            {
              "text": " for values such as temperatures."
            }
          ],
          [
            {
              "text": "Type a value. A setting that differs by nozzle flow has a "
            },
            {
              "bold": "Standard"
            },
            {
              "text": " field and a "
            },
            {
              "bold": "High Flow"
            },
            {
              "text": " field. Empty one to drop that flow's value."
            }
          ],
          [
            {
              "text": "Press "
            },
            {
              "bold": "Reset"
            },
            {
              "text": " under a changed value to go back to Orca Slicer's value."
            }
          ],
          [
            {
              "text": "Go back to the profile's screen and press "
            },
            {
              "bold": "Save"
            },
            {
              "text": " there. Nothing is saved until you do."
            }
          ]
        ]
      },
      {
        "p": [
          {
            "text": "The values shown are Orca Slicer's for the printer and nozzle chosen on the Settings step, so they may differ on another printer type. Layer height and line widths follow the nozzle and the layers, so you cannot change them here."
          }
        ]
      }
    ],
    "link": {
      "text": "Read more: Filaments and profiles in the configuration area",
      "href": "/docs/filaments-section#a-profiles-advanced-settings"
    },
    "source": "ffaaa6e135b577c794eccf825290e6317ea17cded6904a319317431569b3d785"
  },
  "config-slicer-import": {
    "title": "Import your presets",
    "screens": [
      "config:slicer_import/presets"
    ],
    "blocks": [
      {
        "p": [
          {
            "text": "Here you add filament and process presets you made in Bambu Studio or Orca Slicer to the configuration named in the bar. To export them, open the File menu in either program, then Export, then Export Preset Bundle."
          }
        ]
      },
      {
        "ul": [
          [
            {
              "text": "Press "
            },
            {
              "bold": "Choose files"
            },
            {
              "text": " and pick the files you exported."
            }
          ],
          [
            {
              "text": "Clear the tick of each preset you do not want, and change any "
            },
            {
              "bold": "Name"
            },
            {
              "text": "."
            }
          ],
          [
            {
              "text": "For each profile, choose the "
            },
            {
              "bold": "Filament"
            },
            {
              "text": " it goes under."
            }
          ],
          [
            {
              "text": "Press "
            },
            {
              "bold": "Add"
            },
            {
              "text": "."
            }
          ]
        ]
      },
      {
        "p": [
          {
            "text": "A filament preset becomes a filament, and a process preset becomes a profile. Each row names the changed settings that are not taken, and why. Under "
          },
          {
            "bold": "Cannot be added"
          },
          {
            "text": " are the presets PenguinSlicer cannot use. To undo an import, press "
          },
          {
            "bold": "Put back"
          },
          {
            "text": " in the History."
          }
        ]
      }
    ],
    "link": {
      "text": "Read more: Filaments and profiles in the configuration area",
      "href": "/docs/filaments-section#import-from-bambu-studio-or-orca-slicer"
    },
    "source": "786cbe17e6441996ab9f60cf3a4daabc0ae3ac3c14cf40352f4873113a7f66fa"
  },
  "step-layout": {
    "title": "The Layout step",
    "screens": [
      "step:layout"
    ],
    "blocks": [
      {
        "p": [
          {
            "text": "Here you place every instance on the build plate, lying the way it should print. An instance is one copy of a part placed for printing."
          }
        ]
      },
      {
        "ul": [
          [
            {
              "text": "Drag an instance to move it. Drag its round handle to turn it."
            }
          ],
          [
            {
              "text": "Select an instance, then click one of its white patches to lay it on that face. Every instance of that part follows. Hold Alt to change only the selected ones."
            }
          ],
          [
            {
              "text": "Press "
            },
            {
              "bold": "Arrange"
            },
            {
              "text": " to place everything, or "
            },
            {
              "bold": "Auto-orient"
            },
            {
              "text": " to lay parts their best way."
            }
          ]
        ]
      },
      {
        "p": [
          {
            "text": "The line above the view names the first problem that keeps Next off. Under the view, each problem has a red message with a button that fixes it. Instances need more room between them when Supports is on. For how to move instances and the view, press the question-mark button at the right of the toolbar."
          }
        ]
      }
    ],
    "link": {
      "text": "Read more: The Layout step",
      "href": "/docs/layout-step"
    },
    "source": "f03821f80fbfbc82c92b3c4127af65db542e43a04175f0509352fdbea90e3db6"
  },
  "step-parts": {
    "title": "The Parts step",
    "screens": [
      "step:parts"
    ],
    "blocks": [
      {
        "p": [
          {
            "text": "Here you list the parts to print and how many of each you want."
          }
        ]
      },
      {
        "ul": [
          [
            {
              "text": "In Onshape's right panel, click a part in a Part Studio or an Assembly. It arrives with quantity 1. Click it again to add one more."
            }
          ],
          [
            {
              "text": "In a browser tab, set "
            },
            {
              "bold": "Read STL files in:"
            },
            {
              "text": " to the file's units, then drop binary STL files on the upload area, or click it to choose them."
            }
          ],
          [
            {
              "text": "Change a quantity or remove a part in its row."
            }
          ]
        ]
      },
      {
        "p": [
          {
            "text": "When PenguinSlicer cannot use a part, a notification names the part and says why. A file read in the wrong units arrives 25.4 times too large or too small: remove it, switch the units and add it again. Up to 25 different parts and 150 instances in all can be printed together."
          }
        ]
      }
    ],
    "link": {
      "text": "Read more: The Parts step",
      "href": "/docs/parts-step"
    },
    "source": "960a05c044f6cb48c089cde3b1aa761b17e43a464251a533ea83b7a44747d3d5"
  },
  "step-preview": {
    "title": "The Preview step",
    "screens": [
      "step:preview"
    ],
    "blocks": [
      {
        "p": [
          {
            "text": "Here you see what the printer will print. PenguinSlicer slices the parts with Orca Slicer as soon as you open the step."
          }
        ]
      },
      {
        "ul": [
          [
            {
              "text": "Watch the slicing card until the result appears. You can step back while it slices, but any change to the parts, settings or layout starts the slice again."
            }
          ],
          [
            {
              "text": "Check the print time and the filament."
            }
          ],
          [
            {
              "text": "Drag the layer bar at the right of the view to go through the layers. For how to move the view, press the question-mark button under it."
            }
          ]
        ]
      },
      {
        "p": [
          {
            "text": "PenguinSlicer keeps a sliced file for two hours after slicing or after its last print ends, whichever is later. After that, press "
          },
          {
            "bold": "Slice again"
          },
          {
            "text": ". When a slice fails, a red message says what to change, with a button back to the step that fixes it. \"Something went wrong inside PenguinSlicer.\" means the fault is PenguinSlicer's."
          }
        ]
      }
    ],
    "link": {
      "text": "Read more: The Preview step",
      "href": "/docs/preview-step"
    },
    "source": "71a257a06879a5986eebeebacd706bef1843af65ad9f82aac435cc1f9bb6df55"
  },
  "step-send": {
    "title": "The Send step",
    "screens": [
      "step:send"
    ],
    "blocks": [
      {
        "p": [
          {
            "text": "Send the sliced parts to a printer, or download the file."
          }
        ]
      },
      {
        "ul": [
          [
            {
              "text": "Choose the printer in the "
            },
            {
              "bold": "Printer"
            },
            {
              "text": " row. If it is of another printer type or lacks the nozzle, the step says what comes first."
            }
          ],
          [
            {
              "text": "Under "
            },
            {
              "bold": "Print from"
            },
            {
              "text": ", choose the spool."
            }
          ],
          [
            {
              "text": "Check that the build plate is clear and the filament is loaded, then press "
            },
            {
              "bold": "Send"
            },
            {
              "text": ". The print starts at once. "
            },
            {
              "bold": "Show the camera"
            },
            {
              "text": " shows part of the plate."
            }
          ]
        ]
      },
      {
        "p": [
          {
            "text": "After Send, the print card follows the print, with "
          },
          {
            "bold": "Cancel sending"
          },
          {
            "text": " until it starts and "
          },
          {
            "bold": "Stop print"
          },
          {
            "text": " while it prints. At a printer warning, "
          },
          {
            "bold": "Take a picture"
          },
          {
            "text": " shows it. On an H2S you can answer some. Send stays off while the printer is printing and while it reports another nozzle than one you picked. For a P2S, choose "
          },
          {
            "bold": "Download the sliced file"
          },
          {
            "text": " from the Send button's menu."
          }
        ]
      }
    ],
    "link": {
      "text": "Read more: The Send step and the print card",
      "href": "/docs/send-step"
    },
    "source": "4850c7b5d02ae77b1db8a8c9bb1ae1f9312c4e96fa4bb5283405006fb365b916"
  },
  "step-settings": {
    "title": "The Settings step",
    "screens": [
      "step:settings"
    ],
    "blocks": [
      {
        "p": [
          {
            "text": "Here you choose how the parts are printed."
          }
        ]
      },
      {
        "ul": [
          [
            {
              "text": "Choose "
            },
            {
              "bold": "Printer"
            },
            {
              "text": ", "
            },
            {
              "bold": "Nozzle"
            },
            {
              "text": ", "
            },
            {
              "bold": "Build plate"
            },
            {
              "text": ", "
            },
            {
              "bold": "Filament"
            },
            {
              "text": " and then the profile, in that order. Each choice narrows the next."
            }
          ],
          [
            {
              "text": "Set Infill, Walls, Supports or Bed adhesion (a brim, or a raft under the part) for these parts only."
            }
          ],
          [
            {
              "text": "Press "
            },
            {
              "bold": "Advanced settings"
            },
            {
              "text": " to change any other setting."
            }
          ]
        ]
      },
      {
        "p": [
          {
            "text": "A greyed filament cannot be printed on the printer and nozzle you chose. Changing the filament or the profile clears every change you made here and in advanced settings, so choose those two first. When a profile asks for a value the printer cannot take, an amber line names it and Next stays off until you choose another nozzle or profile. On the H2S's 0.8 mm nozzle, set Supports to Off, or every profile PenguinSlicer ships fails at the Preview step."
          }
        ]
      }
    ],
    "link": {
      "text": "Read more: The Settings step",
      "href": "/docs/settings-step"
    },
    "source": "c47e120b0519be8e29e9e14bc720a24f365c87dc4f94ff079ac496600f9c4555"
  }
});
