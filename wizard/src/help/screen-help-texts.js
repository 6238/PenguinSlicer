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
            "text": "Advanced settings holds every slicing setting you can change, under Orca Slicer's own names, sections and explanations."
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
              "text": " for the filament's own values, such as temperatures."
            }
          ],
          [
            {
              "text": "Change a value. A changed setting gets a tinted background, a bar and a dot, and "
            },
            {
              "bold": "Reset"
            },
            {
              "text": " under it puts it back."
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
              "text": " to leave. Escape does not close this view."
            }
          ]
        ]
      },
      {
        "p": [
          {
            "text": "Point at a setting's name to read Orca Slicer's explanation of it. A value the setting cannot take is refused where you type it. Changing the filament or the profile on the Settings step clears every change, and "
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
    "source": "c8dbaa6a97a2f54c3456cb583225dcf88067887cd83a68e5a4df6563735bec0f"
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
            "text": "This task adds a printer type to For download: a printer model and nozzle that PenguinSlicer slices for without sending to. Use it for a printer PenguinSlicer cannot send to yet, such as a P2S, or for a printer that has no printer connector."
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
              "text": " where that size comes both Standard and High Flow."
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
            "text": "The printer type then appears under For download in the Printer menu of the Settings step, and the Send step offers the sliced file as a download. Each model can be listed once. Printers with two nozzles, such as the H2D, are not offered."
          }
        ]
      }
    ],
    "link": {
      "text": "Read more: Printers, printer connectors and nozzles in the configuration area",
      "href": "/docs/printers-section#for-download"
    },
    "source": "2dccc69d5323d0f659e9b46f4f07481f00df1ee499f4941a4c39687d9cd5127a"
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
            "text": "This task adds filaments from PenguinSlicer's catalog to your Onshape group's configuration."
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
            "text": "Each new filament gets one profile, Standard, with Orca Slicer's values and Medium layers. A catalog filament you already have can be added again: the copy takes a number after its name, such as Generic PETG 2. A row that says it is not for one of your printers cannot be printed on that printer. The configuration holds at most 20 filaments."
          }
        ]
      }
    ],
    "link": {
      "text": "Read more: Add a filament and make your own profile",
      "href": "/docs/filaments-and-profiles#add-a-filament"
    },
    "source": "a623f8f2306b2f03c1a75997aee723422b866985dcbd5f2fc602d93d4d81ba6a"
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
            "text": "This task adds a printer to a printer connector, so that everyone in your Onshape group can send to it."
          }
        ]
      },
      {
        "ul": [
          [
            {
              "text": "On the printer's screen, turn on LAN Only Mode and Developer Mode. PenguinSlicer reaches a printer only when both are on."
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
              "text": ". "
            },
            {
              "bold": "Where to find these on the printer's screen"
            },
            {
              "text": " says where."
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
            "text": "The printer connector then connects to the printer, which can take a while. When it worked, a green line says the printer is added. When it did not, the line says what went wrong, such as an access code the printer rejected, and what to check. You can add a P2S, but PenguinSlicer cannot send to one yet: add a P2S under For download to slice for it."
          }
        ]
      }
    ],
    "link": {
      "text": "Read more: Set up a printer",
      "href": "/docs/set-up-a-printer#add-the-printer"
    },
    "source": "d75beb1ae8dec4e55cee55e65126e93cd95f156322f082ee9ee70544f471dec4"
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
            "text": "This task adds a profile to a filament, starting from one of the profiles it already has."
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
              "text": ", such as Strong."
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
              "text": "Choose "
            },
            {
              "bold": "Start from"
            },
            {
              "text": ". The new profile starts with that profile's layers and changes."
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
            "text": "The new profile's screen then opens. Change its Layers and its settings there, and save. Everyone in your Onshape group can then choose it. A name has 1 to 40 characters and differs from the filament's other profiles. Profiles made in the configuration area have not yet been tried on a real print, so watch the first one."
          }
        ]
      }
    ],
    "link": {
      "text": "Read more: Add a filament and make your own profile",
      "href": "/docs/filaments-and-profiles#make-a-profile"
    },
    "source": "f0fecadb1434299a740245d8ad09a67fd7aa3603a803fde6b08e4cc68202fff3"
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
            "text": "This screen shows one printer connector: its status, the kind of computer it runs on, who paired it, and its printers. A printer connector is the small program that passes PenguinSlicer's prints to the printers on its network."
          }
        ]
      },
      {
        "ul": [
          [
            {
              "text": "Change its name, then press "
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
              "text": "Read "
            },
            {
              "bold": "Its printers"
            },
            {
              "text": ". You add printers in the Printers section."
            }
          ],
          [
            {
              "text": "Read "
            },
            {
              "bold": "Moving this printer connector to another computer"
            },
            {
              "text": " before you move it."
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
            "text": "Offline means PenguinSlicer has not heard from it. Check that the computer running the printer connector is on and that the program is running, and restart it there. After a removal, delete the printer connector from that computer if it will not run again: its files hold the printers' access codes."
          }
        ]
      }
    ],
    "link": {
      "text": "Read more: Printers, printer connectors and nozzles in the configuration area",
      "href": "/docs/printers-section#a-printer-connectors-screen"
    },
    "source": "833cfe158a5966f0dd83fd974071245e1c06d7aaddba26809ae453598d33c33d"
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
            "text": "A filament's section holds one filament of your Onshape group's configuration and its profiles. A profile says what a print is for, how thick its layers are and how it changes Orca Slicer's settings."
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
              "text": ", change the "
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
              "text": "Read "
            },
            {
              "bold": "From PenguinSlicer's catalog"
            },
            {
              "text": " to see which catalog filament it is made from."
            }
          ],
          [
            {
              "text": "Press a profile to open it, or "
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
              "text": " to remove it with all its profiles."
            }
          ]
        ]
      },
      {
        "p": [
          {
            "text": "An amber line under the catalog filament means PenguinSlicer can no longer slice with it: add another filament and remove this one. A removal takes the filament and its profiles from everyone in your Onshape group. The configuration needs at least one filament."
          }
        ]
      }
    ],
    "link": {
      "text": "Read more: Filaments and profiles in the configuration area",
      "href": "/docs/filaments-section#a-filaments-section"
    },
    "source": "0f5cb3fbd90cb52253d6645e3f8883719ad625f38ccc010593cb358f74357e09"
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
            "text": "The History lists every saved change to your Onshape group's configuration, newest first, with who made it and when. It keeps the newest 100 saves."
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
              "text": " on an entry to return the configuration to how it was after that save. This undoes later changes, and the History keeps them."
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
              "text": " to load a file saved with Download."
            }
          ]
        ]
      },
      {
        "p": [
          {
            "text": "Download and Put back from a file have not yet been tried inside Onshape's panel. If the file chooser does not open there, open PenguinSlicer in a browser tab and do it from there. A Put back changes the configuration for everyone in your Onshape group."
          }
        ]
      }
    ],
    "link": {
      "text": "Read more: The configuration area and the History",
      "href": "/docs/configuration-area#the-history"
    },
    "source": "3ce446ff760d55528b3c1705d2b9cb4a11a0c0d974a2bba2086a90b52418832c"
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
            "text": "This task pairs a new printer connector with your Onshape group. The printer connector is a small program that runs on a computer on the same network as the printer and passes PenguinSlicer's prints to it."
          }
        ]
      },
      {
        "ul": [
          [
            {
              "text": "On that computer, start the printer connector. "
            },
            {
              "bold": "How to run it"
            },
            {
              "text": " says how."
            }
          ],
          [
            {
              "text": "Type the code the printer connector shows into "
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
            "text": "When it worked, a green line says the printer connector is paired, and Printers lists it. Add its printers next. Leave the printer connector running and the computer on: PenguinSlicer reaches the printer only while both are."
          }
        ]
      }
    ],
    "link": {
      "text": "Read more: Set up a printer",
      "href": "/docs/set-up-a-printer#add-the-printer-connector"
    },
    "source": "5ee63e932f765b8b231f1290b0b23d3e22a2c620ea1f5c150859916994bf0b15"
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
            "text": "A printer's screen holds the printer's name, its connection values and its nozzles."
          }
        ]
      },
      {
        "ul": [
          [
            {
              "text": "Change the name if you like."
            }
          ],
          [
            {
              "text": "Read the serial number, IP address and access code. PenguinSlicer asks the printer connector for them when the screen opens, since only the printer connector keeps the access code. The access code and the IP address each have "
            },
            {
              "bold": "Change"
            },
            {
              "text": ", to give a new one."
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
              "text": " to write every change."
            }
          ]
        ]
      },
      {
        "p": [
          {
            "text": "The values cannot be shown while the printer connector is not connected. The Nozzle menu of the Settings step offers only the nozzles listed here, so keep the list true. "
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
    "source": "5f79007bd999f1faa4a397a4fa0fd9ae79ab5b3f8362a9bb31cb597a4be59845"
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
            "text": "The Printers section lists your Onshape group's printer connectors, each with its printers under it. A printer connector is the small program that links PenguinSlicer to the printers on its network."
          }
        ]
      },
      {
        "ul": [
          [
            {
              "text": "Press a printer connector or a printer to open its screen."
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
              "text": ", add printer types you slice for but do not send to."
            }
          ]
        ]
      },
      {
        "p": [
          {
            "text": "Each printer connector's line says Online or Offline. Offline means PenguinSlicer has not heard from it: check that the computer running the printer connector is on and that the program is running. A printer PenguinSlicer cannot send to says why in amber. A P2S is one: PenguinSlicer slices for it, but cannot send to it yet."
          }
        ]
      }
    ],
    "link": {
      "text": "Read more: Printers, printer connectors and nozzles in the configuration area",
      "href": "/docs/printers-section"
    },
    "source": "275581ccb0cbce573c6efae87cd5c520d0a02f9d29f1bfa9a1911b44ae185407"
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
            "text": "A profile's screen holds one profile of a filament: its name, what it is for, and how it changes Orca Slicer's settings."
          }
        ]
      },
      {
        "ul": [
          [
            {
              "text": "Change the "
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
              "text": "."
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
              "text": ": Thin, Medium or Thick. PenguinSlicer takes Orca Slicer's print settings for each printer and nozzle from this choice."
            }
          ],
          [
            {
              "text": "Read "
            },
            {
              "bold": "What it changes"
            },
            {
              "text": ". Press "
            },
            {
              "bold": "Edit advanced settings"
            },
            {
              "text": " to change a setting, with a value for each nozzle flow where that matters."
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
              "text": " to write everything."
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
            "text": ", then save. Profiles made in the configuration area have not yet been tried on a real print, so watch the first one. "
          },
          {
            "bold": "Remove this profile"
          },
          {
            "text": " moves the parts that use it to the filament's first profile."
          }
        ]
      }
    ],
    "link": {
      "text": "Read more: Filaments and profiles in the configuration area",
      "href": "/docs/filaments-section#a-profiles-screen"
    },
    "source": "2ba67329173b70746c303d18f39b75057f2b5a9fe0ee60da05b9f3ff1079d792"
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
            "text": "This screen sets the profile's changes to Orca Slicer's settings, under Orca Slicer's own names and sections."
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
              "text": " for the filament's values, such as temperatures."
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
              "text": " field. Empty one to take that flow's value away."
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
          ]
        ]
      },
      {
        "p": [
          {
            "text": "The values shown are Orca Slicer's for the printer and nozzle chosen, so they may differ on another printer type. Layer height and line widths follow the nozzle and the Layers, so they cannot be changed here. Nothing is saved yet: go back to the profile's screen and press "
          },
          {
            "bold": "Save"
          },
          {
            "text": " there."
          }
        ]
      }
    ],
    "link": {
      "text": "Read more: Filaments and profiles in the configuration area",
      "href": "/docs/filaments-section#a-profiles-advanced-settings"
    },
    "source": "0ff97a791d1a7842c69bfa6da27155be46bbd9e5ab1b1bcc8ff50a0acaaeb08a"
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
            "text": "This step places every instance on the printer's plate, lying the way it should print. An instance is one copy of a part."
          }
        ]
      },
      {
        "ul": [
          [
            {
              "text": "Drag an instance to move it, and drag its round handle to turn it."
            }
          ],
          [
            {
              "text": "Select an instance, then click one of its white patches to lay it on that face. This lays every instance of that part. Hold Alt to change only the selected ones."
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
            "text": "The status line above the view names the first thing that holds Next. Under the view, a red message says each problem, with a button that fixes it. Instances need more room between them when Supports is on. The view tips, behind the question-mark button at the right of the toolbar, list how to move instances and the view."
          }
        ]
      }
    ],
    "link": {
      "text": "Read more: The Layout step",
      "href": "/docs/layout-step"
    },
    "source": "7de4b24abfbba076615cad7d87b1965e770b9df65b04346d7b4a917ee21e2f25"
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
            "text": "This step holds the list of parts to print, each with its quantity."
          }
        ]
      },
      {
        "ul": [
          [
            {
              "text": "In Onshape's panel, click a part in a Part Studio or an Assembly. It arrives with quantity 1. Click it again to add one more."
            }
          ],
          [
            {
              "text": "In a browser tab, drop binary STL files on the upload area, or click it to choose them. Set "
            },
            {
              "bold": "Read STL files in:"
            },
            {
              "text": " first, since an STL file carries no units."
            }
          ],
          [
            {
              "text": "Change a quantity or remove a part in its row. "
            },
            {
              "bold": "Remove all parts"
            },
            {
              "text": " empties the list."
            }
          ]
        ]
      },
      {
        "p": [
          {
            "text": "A part PenguinSlicer cannot use is not added. A notification names it and says why. A file read in the wrong units arrives 25.4 times too large or too small: remove it, switch the units and add it again. Up to 25 different parts and 150 instances can be printed together."
          }
        ]
      }
    ],
    "link": {
      "text": "Read more: The Parts step",
      "href": "/docs/parts-step"
    },
    "source": "ee62422eeea5aec5e564aa901599255d98986459d58f22a34a59dc16248fd8b0"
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
            "text": "This step slices the parts with Orca Slicer and shows what the printer will print. Slicing starts when you open the step."
          }
        ]
      },
      {
        "ul": [
          [
            {
              "text": "Wait for the slicing card to finish. Slicing goes on if you step back, but any change to the parts, settings or layout starts it again."
            }
          ],
          [
            {
              "text": "Read the print time and the filament. Drag the layer bar at the right of the view to go through the layers. The view tips, behind the question-mark button under the view, say how to move it."
            }
          ]
        ]
      },
      {
        "p": [
          {
            "text": "A sliced file is kept for two hours after slicing, or after its last print ends. After that, press "
          },
          {
            "bold": "Slice again"
          },
          {
            "text": ". When a slice fails, a red message says what to change, with a button back to the step that fixes it. \"Something went wrong inside PenguinSlicer.\" means the fault is PenguinSlicer's own."
          }
        ]
      }
    ],
    "link": {
      "text": "Read more: The Preview step",
      "href": "/docs/preview-step"
    },
    "source": "e4551fdccc5ff69c71898f6b5340657d5ee9066c7517cb4ae76cc3b905de1154"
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
            "text": "This step sends the sliced parts to a printer, or downloads the file."
          }
        ]
      },
      {
        "ul": [
          [
            {
              "text": "Choose the printer in the card's "
            },
            {
              "bold": "Printer"
            },
            {
              "text": " row. A printer of another type may need the parts sliced or laid out again, and the step says which."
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
              "text": ", check the spool the printer will use."
            }
          ],
          [
            {
              "text": "Check that the printer's plate is clear and the filament is loaded, then press "
            },
            {
              "bold": "Send"
            },
            {
              "text": ". The print starts at once, with no question."
            }
          ]
        ]
      },
      {
        "p": [
          {
            "text": "The caret on the Send button offers "
          },
          {
            "bold": "Download the sliced file"
          },
          {
            "text": ", for printing from Orca Slicer or Bambu Studio. Send stays off while the printer reports another nozzle than the one the parts were sliced for, and while it prints: PenguinSlicer does not queue prints. PenguinSlicer slices for a P2S but cannot send to one yet, so download the file for it."
          }
        ]
      }
    ],
    "link": {
      "text": "Read more: The Send step and the print card",
      "href": "/docs/send-step"
    },
    "source": "111ff5f72e87ad0a49cb5addff8b4dd87fc94a8a1237481ac43f9eb3f32283af"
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
            "text": "This step chooses how the parts are printed: the filament, the printer, its nozzle and a profile."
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
              "text": " and then the profile, in that order. Each choice limits the next: a printer the filament cannot be printed on is greyed out."
            }
          ],
          [
            {
              "text": "Use the four quick changes, Infill, Walls, Supports and Brim, for these parts only."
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
              "text": " for any other setting."
            }
          ]
        ]
      },
      {
        "p": [
          {
            "text": "Changing the filament or the profile clears every change you made. When a profile sets a value the printer cannot take, an amber line says so, and Next stays off until you choose another nozzle or profile. On the H2S with its 0.8 mm nozzle, every built-in profile fails at the Preview step, because Orca Slicer refuses their supports there. Choose another nozzle, or a profile with supports off."
          }
        ]
      }
    ],
    "link": {
      "text": "Read more: The Settings step",
      "href": "/docs/settings-step"
    },
    "source": "409fc3170e8157ff0e2dddeaaf03c838c1d439c1df0afb174c9d72a4b5701971"
  }
});
