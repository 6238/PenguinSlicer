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
              "text": " to keep these changes as a profile that everyone in your Onshape group can choose."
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
    "source": "146b2c15a2f24f7b25ea7fd4cf616911f6880eb2dee469a14a9225a03b931bc1"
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
            "text": "Here you add a printer type that PenguinSlicer slices for without sending to it. A printer type is a Bambu Lab model as PenguinSlicer slices for it, listed with one of its nozzles. Use this for a printer PenguinSlicer cannot send to yet, such as a P2S, or one with no printer connector."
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
            "text": "The printer type then appears under For download in the Printer menu of the Settings step, and on the Send step you download the sliced file for it. Each model can be listed once. Printers with two nozzles, such as the H2D, are not offered."
          }
        ]
      }
    ],
    "link": {
      "text": "Read more: Printers, printer connectors and nozzles in the configuration area",
      "href": "/docs/printers-section#for-download"
    },
    "source": "743732daf980200c7d87f479a0b9c9a498462b078ab0c834f84cb1fd861ddfb6"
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
            "text": "Here you add filaments from PenguinSlicer's catalog to your Onshape group's configuration."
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
    "source": "e32fd98b532eab5c9f81746b9687e8f73e0df4b128b7a839f631bf7279bcba64"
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
            "text": "Here you add a printer to a printer connector, so that everyone in your Onshape group can send to it."
          }
        ]
      },
      {
        "ul": [
          [
            {
              "text": "On the printer's touchscreen, turn on LAN Only Mode and Developer Mode. PenguinSlicer reaches a printer only when both are on."
            }
          ],
          [
            {
              "text": "Type a "
            },
            {
              "bold": "Name"
            },
            {
              "text": ", then the printer's "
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
              "text": ". The link "
            },
            {
              "bold": "Where to find these on the printer's screen"
            },
            {
              "text": " shows where each one is on the printer's touchscreen."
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
            "text": "The printer connector then connects to the printer, which can take a while. A green line says when the printer is added. If it is not, the line says what went wrong, such as an access code the printer rejected, and what to check. A P2S can be added, but PenguinSlicer cannot send to one yet."
          }
        ]
      }
    ],
    "link": {
      "text": "Read more: Set up a printer",
      "href": "/docs/set-up-a-printer#add-the-printer"
    },
    "source": "b36276238147b1eaae8612464c1edca1231ca96023322887d1adfc8db601beca"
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
              "text": ", such as brackets that carry a load. Other users see it when they point at the profile on the Settings step."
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
            "text": "The new profile's screen then opens. Change its layers and settings there, and save. Everyone in your Onshape group can then choose it. Nobody has yet printed with a profile made here, so watch its first print."
          }
        ]
      }
    ],
    "link": {
      "text": "Read more: Add a filament and make your own profile",
      "href": "/docs/filaments-and-profiles#make-a-profile"
    },
    "source": "fa89252859bbd537682a6ff5011f4ff13efc77b22214322a1ab85e5f70a2021c"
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
            "text": "Here you rename or remove one printer connector, the small program that passes PenguinSlicer's prints to the printers on its network. The screen also shows its status, the kind of computer it runs on, who paired it, and its printers."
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
              "text": "Before you move it to another computer, follow "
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
            "text": "Offline means PenguinSlicer has not heard from it. Check that the computer running the printer connector is on, and start the printer connector if it is not running. You add printers in Printers, not here. After a removal, delete the printer connector from that computer if it will not run again, because its files hold the printers' access codes."
          }
        ]
      }
    ],
    "link": {
      "text": "Read more: Printers, printer connectors and nozzles in the configuration area",
      "href": "/docs/printers-section#a-printer-connectors-screen"
    },
    "source": "acd978a217fabcb9096c09f1ef9c25ee19b2b4daa0b5166f110ea6f6ed48b48a"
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
            "text": "Here you rename or remove one filament of your Onshape group's configuration, and reach its profiles. A profile says what a print is for, how thick its layers are and which of Orca Slicer's settings it changes."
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
              "text": " to remove it with all its profiles, for everyone in your Onshape group."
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
    "source": "acd99fd21bbf1ae019a7b12c63439b731563eae914aceeb61f4775ba7cde3679"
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
            "text": "Here you see every saved change to your Onshape group's configuration, newest first, with who made it and when, and you can undo changes. PenguinSlicer keeps the newest 100 saves."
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
            "text": "A Put back changes the configuration for everyone in your Onshape group. Nobody has yet tried Download or Put back from a file inside Onshape's right panel. If the file chooser does not open there, open PenguinSlicer in a browser tab and do it there."
          }
        ]
      }
    ],
    "link": {
      "text": "Read more: The configuration area and the History",
      "href": "/docs/configuration-area#the-history"
    },
    "source": "33167954a267503df00d9e17c836b85f9171c88ef31bb02ed8b5ab3b64a68f8d"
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
            "text": "Here you pair a new printer connector with your Onshape group. The printer connector is a small program that runs on a computer on the same network as the printer and passes PenguinSlicer's prints to it."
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
    "source": "25d1fa3bf6cd1e5bcde99f1a943956c3b0b251f6f08e0d75063c326abe6a14d4"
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
            "text": "Here you change one printer's name, its serial number, IP address and access code, and its nozzles. PenguinSlicer asks the printer connector for those three values when you open this screen, since only the printer connector keeps the access code."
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
              "text": "When the printer's access code or IP address has changed, press "
            },
            {
              "bold": "Change"
            },
            {
              "text": " after that value and type the new one."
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
              "text": ", list every nozzle you fit on this printer, by size and flow. Press "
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
            "text": "While the printer connector is not connected, the three values cannot be shown. The Nozzle menu of the Settings step offers the nozzles listed here and the one fitted now, so add each nozzle you own. "
          },
          {
            "bold": "Remove this printer"
          },
          {
            "text": " stops everyone in your Onshape group from sending to it."
          }
        ]
      }
    ],
    "link": {
      "text": "Read more: Printers, printer connectors and nozzles in the configuration area",
      "href": "/docs/printers-section#a-printers-screen"
    },
    "source": "93520c29eb8621a157e687334bfc61db00c837d33273cff7c63d0e5cf05e873b"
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
            "text": "Here you see your Onshape group's printer connectors, each with its printers under it. A printer connector is the small program that links PenguinSlicer to the printers on its network."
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
              "text": " to pair a new one, then add its printers under it."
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
    "source": "c596cffe6a0a0a9b20d3327499d09c16c7a5bd62aa1f9207d02a347f0399d018"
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
              "text": ". Other users see what it is for when they choose a profile."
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
            "text": ". Nobody has yet printed with a profile made here, so watch its first print."
          }
        ]
      }
    ],
    "link": {
      "text": "Read more: Filaments and profiles in the configuration area",
      "href": "/docs/filaments-section#a-profiles-screen"
    },
    "source": "3b4b82af33dede8d153dc28fa2ee279cbbff2d509a34ce712705087b4118586f"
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
            "text": "Here you choose how the parts are printed: the filament, the printer, its nozzle and a profile."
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
              "bold": "Filament"
            },
            {
              "text": ", "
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
              "text": " and then the profile, in that order. Each choice narrows the next."
            }
          ],
          [
            {
              "text": "Set Infill, Walls, Supports or Brim for these parts only."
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
            "text": "A greyed printer cannot print the filament you chose. Pick another filament first, or another printer. Changing the filament or the profile clears every change you made here and in advanced settings, so choose those two first. When a profile asks for a value the printer cannot take, an amber line names it and Next stays off until you choose another nozzle or profile. On the H2S's 0.8 mm nozzle, set Supports to Off, or every profile PenguinSlicer ships fails at the Preview step."
          }
        ]
      }
    ],
    "link": {
      "text": "Read more: The Settings step",
      "href": "/docs/settings-step"
    },
    "source": "29869dfc9d2ab4fdbc2453f275276e0a301ad2fd26cbd79f51e42abda712c54a"
  }
});
