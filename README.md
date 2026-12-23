# Text-Based_RPG
## Description
A text-based roguelite RPG with single-player and cooperative multiplayer gameplay. The player(s) explores procedurally generated dungeons, fights enemies, collected randomized equipment, and move through progressively harder dungeon floors.

This game is played through a Command Line Interface (CLI) with a dynamic ASCII dashboard. The project utilizes many object-oreinted design principles and patterns, including encapsulation, polymorphism, the single responsibility principle, command patterns, memento pattern, and the state pattern.

Players can save and load their progress, as well as undo or redo each gameplay turn.


## Author
Tony Pescatore

## Table of Contents

- [Running The Game](#running-the-game)
    - [Multiplayer Lobby](#multiplayer-lobby)
- [Entities](#entities)
- [Equipment](#equipment)
- [Tiles](#tiles)
- [Spells](#spells)
- [Command Line Interface Guide](#command-line-interface-guide)
    - [Singleplayer Gameplay Commands](#singleplayer-gameplay-commands)
    - [Multiplayer Gameplay Commands](#multiplayer-gameplay-commands)
    - [Debug/Testing Commands](#debugtesting-commands)
- [Design Decisions](#design-decisions)
    - [Known Issues and Future Improvements](#known-issues-and-future-improvements)

## Running The Game
[Table of Contents](#table-of-contents)

Run the game by entering the following command in your terminal:

```
python main.py
```

The title screen will display the available options for starting a new game, loading an existing save, or exiting the game.

### Starting a New Game

```
new game [width] [height] [class]
```

- Width and height must be integers between 5 and 50 inclusive.
- The player must select either Warrior or Mage.
- Only one player entity exists during a standard roguelite run.
- The player will always have an entity ID of 1.

Example:
```
new game 15 15 warrior
```

### Dungeon Progression

The player must navigate through each procedurally generated dungeon floor while fighting enemies and collecting equipment to the survive the higher floors.

When you reach the exit tile, the player can advance to the next floor by using:

```
next floor
```

### Multiplayer Lobby

The multiplayer menu can be opened from the title screen using:

```
multiplayer
```

To host, enter `create` (default port 5000) or `create [port]` and select a unique nickname. To join from another computer on the same trusted local network, enter `join [host IPv4 address] [port]` and select a nickname. On the host computer, run `ipconfig` in a separate Windows terminal to find the active network adapter's IPv4 address. A second game instance on the same computer can join using `127.0.0.1`. The host's firewall must allow the selected connection on the private network.

The server assigns each client a unique ID. The lobby supports 2–4 players, and each player must select a class and ready up before the host can start.

Commands below do not follow pattern of gameplay commands, as they are used within the multiplayer lobby and for network communication

| Command | Description |
| --- | --- |
| `class warrior` / `class mage` | Select a character class |
| `ready` / `unready` | Update ready status |
| `chat [message]` | Send a message as Name (ID): message |
| `refresh` or Enter | Display current lobby and chat updates - Updates will also occur naturally |
| `start` / `start [width] [height]` | Host-only request to start once all players are ready |
| `leave` | Return to the multiplayer menu |
| `quit` | Exit the game and clean up connections |

- All players will automatically transition to the dungeon UI when the host starts the game.
- Players cannot join an active dungeon run.
- When all remaining players are defeated, the host can return the party to the lobby without disconnecting its members.
- Players must ready up again before starting another run.

### Exiting The Game

Exit the game by using the keyboard interrupt or by entering `quit` as a command.


## Entities
[Table of Contents](#table-of-contents)

### Player Entities
- **Warrior**

| Stat | Base Value |
| :-------------: |:-------------:|
| Health         | 120 |
| Attack      |  15    |
| Defence      | 10 |
| Speed        | 5 |
| Attack Type | Melee |

- **Mage**

| Stat | Base Value |
| :-------------: |:-------------:|
| Health         | 70 |
|  Mana  |  100  |
|  Spell Power  |  25  |
| Attack      |  8    |
| Defence      | 4 |
| Speed        | 5 |
| Attack Type | Melee / Caster |


### Non-player Entities
- **Goblin**

| Stat | Base Value |
| :-------------: |:-------------:|
| Health         | 45 |
| Attack      |  12    |
| Defence      | 3 |
| Speed        | 6 |
| Attack Type | Melee |
| Item Drop Chance| 20 |

- **Skeleton**

| Stat | Base Value |
| :-------------: |:-------------:|
| Health         | 60 |
| Attack      |  10    |
| Defence      | 8 |
| Speed        | 4 |
| Attack Type | Ranged |
| Item Drop Chance| 35 |

- **Ogre**

| Stat | Base Value |
| :-------------: |:-------------:|
| Health         | 150 |
| Attack      |  20    |
| Defence      | 1 |
| Speed        | 3 |
| Attack Type | Melee |
| Item Drop Chance| 70 |

## Equipment
[Table of Contents](#table-of-contents)

- None
- IronSword
- CursedDagger
- MageStaff
- IronChestplate
- LeatherTunic
- ScoutArmor
- RingOfTheSorcerer
- AmuletOfVitality
- RingOfHaste

### Consumables

- SmallHealthPotion
- GreaterHealthPotion
- SuperiorHealthPotion
- ManaPotion
- TurtleMasterPotion

### Equipment Rarity

| Rarity | Additional Effects | Bonuses Per Effect |
| :-------------: | :-------------: |:-------------:|
| Common | 0 | 0 |
| Uncommon | 0 | 1-5 |
| Rare | 0 | 4-10 |
| Epic | 1 | 4-10 |
| Ancient | 1 | 10-15 |
| Unique | 2 | 9-13 |
| Legendary | 3 | 9-13 |
| Exotic | 4 | 14-20 |

## Tiles
[Table of Contents](#table-of-contents)

| Tiles | Description |
| :-------------: |:-------------:|
| Floor         | Standard tile |
| Wall      |  An impassable tile     |
| ShallowWater      | Tile that imposes a speed debuff of -2 on the player |
| Forest        | Tile that grants the entity +5 defence and a speed debuff of -2 |

## Spells
[Table of Contents](#table-of-contents)

| Spells | Description |
| :-------------: |:-------------:|
| Fireball         | Deals high damage |
| Heal      |  Heals the targets health    |
| Frostbolt      | Deals lower damage and applies -2 speed debuff |

## Command Line Interface Guide
[Table of Contents](#table-of-contents)

**Description:** This is a guide to the Command Line Interface to be used to play the game. It will outline and define the commands that are currently supported within the game. It is split between the gameplay and debug/testing commands.

### Singleplayer Gameplay Commands


#### New Game
**Description:** Will start a new roguelite run by procedurally generating a dungeon floor with the provided width and height and spawning the selected player class at the entrance. Previous game state and command history will be cleared.

**Called as:** new game [width] [height] [class]

**Constraints:** Width and height must be integers between 5 and 50 inclusive. Class must be either Warrior or Mage.

**Undoable/Redoable:** False

**Allowed during standard run:** True - Starts a new run and replaces the current run

**Allowed after Game Over:** True - Allows the player to start a new run

#### Next Floor
**Description:** Will procedurally generate the next dungeon floor and move the player to its entrance. The player's character, equipment, backpack, and active status effects will be preserved. The previous dungeon floor, its enemies, and command history will be discarded.

**Called as:** next floor

**Constraints:** A dungeon run must be active, the player must be alive, and the player must be occupying the exit tile of the current dungeon floor.

**Undoable/Redoable:** False

**Allowed during standard run:** True

**Allowed after Game Over:** False

#### Move
**Description:** Will move the given entity to the specified grid position if it is within movement range and is a valid position.

**Called as:** move [id] [x] [y]

**Constraints:** id must be an integer within the current entity list and (x,y) must correspond to a valid grid position for the entity to occupy.

**Undoable/Redoable:** True

**Allowed during standard run:** True

**Allowed after Game Over:** False

#### Attack
**Description:** The first entity will attack the second entity with damage being calculated using the attacker's attack and the defender's defence. When the defender's health reaches zero, they will die and receive the "Dead" status.

**Called as:** attack [attacker_id] [defender_id]

**Constraints:** Both IDs must be integers within the current entity list and the defender must be within the attack range of the attacker.

**Undoable/Redoable:** True

**Allowed during standard run:** True

**Allowed after Game Over:** False

#### Cast
**Description:** The first entity will cast a spell on the target entity. This can deal damage using spell power and the spell damage modifier against the target's defence, heal the target, or apply an effect to them. When a target's health reaches zero, they will die and receive the "Dead" status.

**Called as:** cast [caster_id] [target_id] [spell_name]

**Constraints:** Both IDs must be integers within the current entity list and the target must be within the spell range of the caster. The spell must exist within the valid spell list.

**Undoable/Redoable:** True

**Allowed during standard run:** True - If the player is a Mage

**Allowed after Game Over:** False

#### Tick
**Description:** Advances the game to the next turn. Turns start at 1 and increase by 1 when tick is called.

**Called as:** tick

**Constraints:** Map must be created.

**Undoable/Redoable:** True

**Allowed during standard run:** True - Used for the player to wait, otherwise turn processing is done automatically following gameplay actions

**Allowed after Game Over:** False

#### Pickup
**Description:** Will pick up the item with the given ID at the given entity's current location, if it is present.

**Called as:** pickup [id] [item_id]

**Constraints:** id must be an integer within the current entity list, the item with the matching item_id must be located on the same tile as the entity, and the entity must have space in their backpack for the item.

**Undoable/Redoable:** True

**Allowed during standard run:** True

**Allowed after Game Over:** False

#### Drop
**Description:** Will drop the item with the given ID at the given entity's current location.

**Called as:** drop [id] [item_id]

**Constraints:** id must be an integer within the current entity list and an item with the matching item_id must be within the entity's backpack.

**Undoable/Redoable:** True

**Allowed during standard run:** True

**Allowed after Game Over:** False

#### Swap
**Description:** Will equip the provided item in the specified inventory slot of the given entity.

**Called as:** swap [id] [slot] [item_id]

**Constraints:** The item must correspond to a valid item and item ID. id must be an integer within the current entity list and slot must be within the list of valid equipment slots.

**Undoable/Redoable:** True

**Allowed during standard run:** True

**Allowed after Game Over:** False

#### Use
**Description:** Will use the consumable with the given item ID on the matching entity.

**Called as:** use [id] [item_id]

**Constraints:** id must be an integer within the current entity list and item_id must correspond to a valid consumable within the given entity's backpack.

**Undoable/Redoable:** True

**Allowed during standard run:** True

**Allowed after Game Over:** False

#### Inventory
**Description:** Will display the current inventory of the provided entity.

**Called as:** inventory [id]

**Constraints:** An entity with a matching ID must exist.

**Undoable/Redoable:** False

**Allowed during standard run:** True

**Allowed after Game Over:** True - Does not alter game state

#### Inspect
**Description:** Will display the statistics of an entity given its ID.

**Called as:** inspect [id]

**Constraints:** id must be an integer that corresponds to a valid entity within the entity list.

**Undoable/Redoable:** False

**Allowed during standard run:** True

**Allowed after Game Over:** True - Does not alter game state

#### Tile
**Description:** Will display a description of the tile at the given grid position.

**Called as:** tile [x] [y]

**Constraints:** (x,y) must be integers within the current grid bounds and the map must have been created.

**Undoable/Redoable:** False

**Allowed during standard run:** True

**Allowed after Game Over:** True - Does not alter game state

#### State
**Description:** Will display the current behavioral state of the specified non-player entity.

**Called as:** state [id]

**Constraints:** id must be a valid integer, correspond to an existing entity ID, and correspond to a non-player entity.

**Undoable/Redoable:** False

**Allowed during standard run:** True

**Allowed after Game Over:** True - Does not alter game state

#### Map
**Description:** Will display an ASCII representation of the entire current dungeon floor, including terrain, entities, loot, and the entrance and exit tiles. Unlike the local viewport displayed within the UI, this command displays the entire dungeon floor.

**Called as:** map

**Constraints:** A dungeon floor must have been generated.

**Undoable/Redoable:** False

**Allowed during standard run:** True

**Allowed after Game Over:** True - Does not alter game state

#### UI
**Description:** Will render the current gameplay interface. This includes the player's statistics, active modifiers, status effects, equipment, backpack, local dungeon viewport, available movement positions, entities, dungeon information, recent actions, contextual hints, and available commands.

**Called as:** ui

**Constraints:** A map must have been created and a dungeon run must exist.

**Undoable/Redoable:** False

**Allowed during standard run:** True

**Allowed after Game Over:** True - Does not alter game state

#### State-Info
**Description:** Displays metadata about the current session, including turn count, active entities, and save status.

**Called as:** state-info

**Constraints:** Game state must be created and active.

**Undoable/Redoable:** False

**Allowed during standard run:** True

**Allowed after Game Over:** True - Does not alter game state

#### Undo
**Description:** Undoes the most recent command if it is able to be undone. During a standard roguelite run, this will restore the game state to before the player's previous turn, including the resulting enemy actions and turn processing.

**Called as:** undo

**Constraints:** An undoable command must be within the undo stack.

**Undoable/Redoable:** False

**Allowed during standard run:** True

**Allowed after Game Over:** True - Allows the player to undo the turn that resulted in their death

#### Redo
**Description:** Redoes the most recently undone command if it is able to be redone. During a standard roguelite run, this will restore the resulting game state of the previously undone turn without recalculating randomized outcomes.

**Called as:** redo

**Constraints:** A redoable command must be within the redo stack.

**Undoable/Redoable:** False

**Allowed during standard run:** True

**Allowed after Game Over:** True

#### History
**Description:** Summarizes the list of recent commands in the undo and redo stacks.

**Called as:** history

**Constraints:** None

**Undoable/Redoable:** False

**Allowed during standard run:** True

**Allowed after Game Over:** True

#### Save
**Description:** Captures a snapshot of the game state via the Memento Pattern and converts it to JSON through GameStateManager. The save data is then written to the given file name and the save status is updated.

**Called as:** save [filename]

**Constraints:** Game state must be created and active.

**Undoable/Redoable:** False - Persistence action only

**Allowed during standard run:** True

**Allowed after Game Over:** True

#### Load
**Description:** Reads the specified file, parses and validates the save data, restores the game state, and updates the session's save status.

**Called as:** load [filename]

**Constraints:** A valid save file must exist that matches the given file name.

**Undoable/Redoable:** False - Persistence action only

**Allowed during standard run:** True

**Allowed after Game Over:** True - Allows the player to restore a previously saved game

#### Quit
**Description:** Will terminate the current game session and exit the Command Line Interface.

**Called as:** quit

**Constraints:** None

**Undoable/Redoable:** False

**Allowed during standard run:** True

**Allowed after Game Over:** True


### Multiplayer Gameplay Commands

**Notes:**
    - Multiplayer commands do not require the player's entity ID, as the server uses the requesting client's assigned ID to identify their player entity.
    - Each living and connected player can perform one successful gameplay action per turn. Once all available players have acted, enemy actions, and turn processing will occur.
    - Invalid gameplay commands, informational commands, and chat messages do not consume a player's turn.
    - Undo, redo, save, and load are not currently supported during multiplayer runs.

#### Move
**Description:** Will move the player's character to the specified grid position if it is within movement range and is a valid position.

**Called as:** move [x] [y]

**Constraints:** (x,y) must be integers that correspond to a valid, unoccupied grid position within the player's movement range. The player must be alive and must not have already acted during the current turn.

**Undoable/Redoable:** False

**Consumes Turn:** True

**Allowed during standard run:** True

**Allowed after Game Over:** False

#### Attack
**Description:** The player's character will attack the specified enemy entity with damage being calculated using the attacker's attack and the defender's defence. When the defender's health reaches zero, they will die and receive the "Dead" status.

**Called as:** attack [target_id]

**Constraints:** target_id must be an integer that corresponds to a living enemy entity within attack range. Players cannot attack other party members. The player must be alive and must not have already acted during the current turn.

**Undoable/Redoable:** False

**Consumes Turn:** True

**Allowed during standard run:** True

**Allowed after Game Over:** False

#### Cast
**Description:** The player's character will cast a spell on the specified target entity. This can deal damage using spell power and the spell damage modifier against the target's defence, heal the target, or apply an effect to them. When a target's health reaches zero, they will die and receive the "Dead" status.

**Called as:** cast [target_id] [spell_name]

**Constraints:** target_id must correspond to a valid living entity within the spell range of the caster. The spell must exist within the valid spell list and the player must have sufficient mana. Offensive and control spells cannot target party members, while support spells can target living party members, including the caster. The player must be alive, a mage, and must not have already acted during the current turn.

**Undoable/Redoable:** False

**Consumes Turn:** True

**Allowed during standard run:** True - If the player is a Mage

**Allowed after Game Over:** False

#### Pickup
**Description:** Will pick up the item with the given ID at the player's current grid position, if it is present.

**Called as:** pickup [item_id]

**Constraints:** item_id must correspond to an item located on the same tile as the player. The player must have space in their backpack for the item, must be alive, and must not have already acted during the current turn.

**Undoable/Redoable:** False

**Consumes Turn:** True

**Allowed during standard run:** True

**Allowed after Game Over:** False

#### Drop
**Description:** Will drop the item with the given ID at the player's current grid position.

**Called as:** drop [item_id]

**Constraints:** item_id must correspond to an item within the player's backpack. The player must be alive and must not have already acted during the current turn.

**Undoable/Redoable:** False

**Consumes Turn:** True

**Allowed during standard run:** True

**Allowed after Game Over:** False

#### Swap
**Description:** Will equip the provided item in the specified equipment slot of the player's character.

**Called as:** swap [slot] [item_id]

**Constraints:** item_id must correspond to a valid item within the player's backpack. slot must be within the list of valid equipment slots and must be compatible with the specified item. The player must be alive and must not have already acted during the current turn.

**Undoable/Redoable:** False

**Consumes Turn:** True

**Allowed during standard run:** True

**Allowed after Game Over:** False

#### Use
**Description:** Will use the consumable with the given item ID on the player's character.

**Called as:** use [item_id]

**Constraints:** item_id must correspond to a valid consumable within the player's backpack. The player must be alive and must not have already acted during the current turn.

**Undoable/Redoable:** False

**Consumes Turn:** True

**Allowed during standard run:** True

**Allowed after Game Over:** False

#### Inventory
**Description:** Will display the player's current equipment, backpack, and available loot at their current grid position through the multiplayer dashboard.

**Called as:** inventory

**Constraints:** A multiplayer dungeon run must be active.

**Undoable/Redoable:** False

**Consumes Turn:** False

**Allowed during standard run:** True

**Allowed after Game Over:** False

#### Wait
**Description:** Will skip the player's action for the current turn. Once all remaining eligible players have acted or waited, enemy actions and turn processing will occur automatically.

**Called as:** wait

**Constraints:** The player must be alive and must not have already acted during the current turn.

**Undoable/Redoable:** False

**Consumes Turn:** True

**Allowed during standard run:** True

**Allowed after Game Over:** False

#### Descend
**Description:** Indicates that the player is ready to advance to the next dungeon floor. Once all eligible party members have used this command during the same turn, the server will procedurally generate the next dungeon floor and move the surviving party members to it.

**Called as:** descend OR next floor

**Constraints:** All living and connected party members must be within 3 walkable tiles of the staircase. The requesting player must be alive and must not have already acted during the current turn. All eligible players must choose to descend during the same turn for the floor transition to occur.

**Undoable/Redoable:** False

**Consumes Turn:** True

**Allowed during standard run:** True

**Allowed after Game Over:** False

#### Map
**Description:** Will toggle the player's dungeon dashboard between the local viewport and an ASCII representation of the entire current dungeon floor, including terrain, entities, loot, and entrance and exit tiles.

**Called as:** map

**Constraints:** A multiplayer dungeon floor must have been generated.

**Undoable/Redoable:** False

**Consumes Turn:** False

**Allowed during standard run:** True

**Allowed after Game Over:** False

#### Chat
**Description:** Will send a chat message to the server, which will broadcast the message to all connected players. Messages are displayed alongside the sender's nickname and assigned client ID.

**Called as:** chat [message]

**Constraints:** The player must be connected to a multiplayer session and the message must not be empty.

**Undoable/Redoable:** False

**Consumes Turn:** False

**Allowed during standard run:** True

**Allowed after Game Over:** True

#### Refresh
**Description:** Will request the latest multiplayer lobby or dungeon information from the server and refresh the player's dashboard. The UI also automatically refreshes when updated information is received from the server, making this command optional during interactive gameplay.

**Called as:** refresh

**Constraints:** The player must be connected to a multiplayer session.

**Undoable/Redoable:** False

**Consumes Turn:** False

**Allowed during standard run:** True

**Allowed after Game Over:** True

#### Restart / Lobby
**Description:** Will return all connected party members to the multiplayer lobby following Game Over. Existing client connections, assigned player IDs, nicknames, and selected character classes will be preserved. Player readiness will be reset and the completed dungeon run will be discarded.

**Called as:** restart OR lobby

**Constraints:** The requesting player must be the current lobby host and all remaining party members must have been defeated.

**Undoable/Redoable:** False

**Consumes Turn:** False

**Allowed during standard run:** False

**Allowed after Game Over:** True - Host only

#### Leave
**Description:** Will disconnect the player from the current multiplayer session and return them to the multiplayer menu. The server will update the remaining clients accordingly. If the player is running the local server, the server will be shut down and all remaining clients will be disconnected.

**Called as:** leave

**Constraints:** The player must be connected to a multiplayer session.

**Undoable/Redoable:** False

**Consumes Turn:** False

**Allowed during standard run:** True

**Allowed after Game Over:** True

#### Quit
**Description:** Will terminate the player's multiplayer session, close their connection to the server, and exit the Command Line Interface. If the player is running the local server, the server will also be shut down and all remaining clients will be disconnected.

**Called as:** quit

**Constraints:** None

**Undoable/Redoable:** False

**Consumes Turn:** False

**Allowed during standard run:** True

**Allowed after Game Over:** True


### Debug/Testing Commands

**Description:** These commands are primarily used for testing and debugging individual gameplay mechanics outside of a standard roguelite run. They allow for manual map creation, terrain modification, entity and item spawning, and manipulation of enemy behavioral states.

#### Init Map
**Description:** Will create a map with the provided width and height. This command is primarily used for testing individual gameplay mechanics without procedurally generating a dungeon floor.

**Called as:** init map [width] [height]

**Constraints:** Width and height must be integers between 5 and 50 inclusive.

**Undoable/Redoable:** True

**Allowed during standard run:** True - Replaces the current map rather than starting a new roguelite run

**Allowed after Game Over:** True

#### Set Tile
**Description:** Will set the tile at a given grid position to be the provided tile type.

**Called as:** set tile [x] [y] [tile_type]

**Constraints:** tile_type must be within the list of valid tile types, (x,y) must be integers within the current grid bounds, and the map must have been created.

**Undoable/Redoable:** True

**Allowed during standard run:** False

**Allowed after Game Over:** False

#### Spawn
**Description:** Will spawn the specified entity or item at the given grid position.

**Called as:**
- spawn [entity_type] [x] [y] -> Spawns entity at given coordinates
- spawn loot [item_name] [x] [y] -> Spawns loot at given coordinates

**Constraints:** (x,y) must be integers within the current grid bounds and the map must have been created.
- **Spawn Entity:** entity_type must be within the list of valid entity types and there must not be any other entity already present at the given grid position.
- **Spawn Loot:** item_name must be within the list of valid equipment types.

**Undoable/Redoable:** True

**Allowed during standard run:** False

**Allowed after Game Over:** False

#### Give
**Description:** Will give the item with the given name to the matching entity.

**Called as:** give [id] [item_name]

**Constraints:** id must be an integer within the current entity list and item_name must correspond to a valid item.

**Undoable/Redoable:** True

**Allowed during standard run:** False

**Allowed after Game Over:** False

#### Simulate
**Description:** Executes the specified non-player entity's current behavioral state. This allows for testing enemy behavior without processing an entire gameplay turn.

**Called as:** simulate [id]

**Constraints:** id must be a valid integer, correspond to an existing entity ID, and correspond to a non-player entity.

**Undoable/Redoable:** True

**Allowed during standard run:** False

**Allowed after Game Over:** False

#### Force
**Description:** Forces an entity into a specific behavioral state for testing and debugging.

**Called as:** force [id] [state_name]

**Constraints:** id must be a valid integer, correspond to an existing entity ID, and correspond to a non-player entity. state_name must be a valid state for the corresponding entity's state manager.

**Undoable/Redoable:** True

**Allowed during standard run:** False

**Allowed after Game Over:** False

## Design Decisions
[Table of Contents](#table-of-contents)

**Description:** The following design decisions will provide an overview of each section of the project as well as a breif explanation of why and how some mechanics are implemented the way that they are. Each section was split using bullet points to avoid a large convulated block of text forming when new features or designs are added to the project.

### Grid 
- The grid is used as the worlds coordinate system that will track entity positions, tile states, and occupancy across the multiple tile types within the game. The grid is represented by a 2D matrix of Tiles. 
- This grid can range from 5x5 to a max of 50x50 Tiles. It is initialized in such a way that all tiles are passable and open floor tiles. 
- It has a get_stats function which is used to get the stats of the tile at the designated grid position.
- It has is_passable, within_bounds, is_valid_grid_position, etc. helper functions which help to verify the values that interact with the grid, especially in the CLI.
- Grid distances will be calculating using Manhattan Distance.
- When using A* pathing, entities will not block their tiles. So you will be able to move through entities but will not be able to end on the same tile as an entity.
- Creates and resotres its own memento to follow Single Responsibility Principle.

### Tiles
- Tiles are what make up the grid. Each Tile has its typing, a boolean determining whether they are passable or not for collision/movement restrictions, and a list of occupants. 
- Each tile can have more than 1 occupant, which will be represented by a list of entity IDs, or if there are no occupants it will be instead be filled with the empty tile constant value. 
- Each tile also has an item_list for loot that can be picked up, dropped, or spawned at the tile location.
- Impassable tiles also block Line of sight for ranged/magic attacks.
- There are only 4 valid tile types, which are: Floor, Wall, ShallowWater, and Forest. 
    - **Floor Tiles:** Act as open tiles which are passable and will not impede movement in anyway. 
    - **Wall Tiles:** Impassable tiles that will be used to enforce spatial boundaries and colision. 
    - **ShallowWater Tiles:** Passable tiles that apply a negative modifier that will impede the movement of its occupant(s).
    - **Forest Tiles:** Passable tiles that apply positive modifier to entity defence as well as impeding their movement slightly.

### Spells
- Spells are their own class each with their own spell attack ranges, spell damage modifiers, and spell effects.
- Three types of spells exist:
    - **Offensive:** Purely damage based magic.
    - **Support:** Supports the targetted entity with healing.
    - **Control:** Deals lower damage but applies debuffs to targets.
- Standard healing spells cannot revive characters from the dead, adn these specialized spells must revive the entity before it disappears completely, similar to death saves in Dungeon and Dragons 5e.

### Attacks
- Currently there are two types of attacks that can be made, excluding spellcasting. The only difference currently is their attack ranges.
    - **Melee:** Physical attacks made within 1 tile.
    - **Ranged:** Physical attacks made within 3 tiles.

### Entities
- Entities include both player and monster classes which use base stats and conditional modifiers to get their final stat values. Entities have the following stats: id, type, position, health, attack, defence, speed, inventory, and active_modifiers. These can be added to in some cases, such as with the player Mage class which adds mana and spell power. 
- Max Health and Max Mana is tracked to allow for consumables to refill health and mana, it also prevents any overflow errors with those consumables. They also allow for percentages to be accurately used based on max health/mana of an entity instead of on their current health and for easier tracking of damage during combat. 
- The entity's inventory will be filled with 3 pieces of equipment with only 1 of each type being allowed to be eqipped at a time. 
- Entities will have a dictionary of active modifiers which will contain two keys, Flat_modifiers and Percent_modifiers, which will make it significantly easier to calculate the entities final stats with these modifiers taken into account.
- Entities will have 5 spaces open for their backpack, this is where they store their items in their inventory as well as any backup items and consumables.
- When an entity dies they will remain on the map for 3 turns, for looting purposes, and will be given the "Dead" status as a temporary buff. This will prevent them from making any actions or being targetted, but will keep them present on the map.
- After 3 turns on the map, the "Dead" entity will be removed from the game completely.
- Creates and resotres its own memento to follow Single Responsibility Principle.
- Player entity will always have an entity_id of 1 because it is created first when the dungeon is generated.
- Enemies have different probabilities of dropping loot:
    - Goblin: 20%
    - Skeleton: 35%
    - Ogre: 70%

### Equipment
- The equipment class represents items that will be held within an entity's inventory. There are only 3 types, weapon, armor, and accessory, all of which can only have 1 equipped in a single slot at a time. These items will have modifiers that will be to calculate the final stat values for the entity that they are equipped to. 
- The items themselves will inherit the Equipment class then add their own stats to it so make getting the stats from each item simpler.
- New items consumables will inherit the Equipment class but expand on it with two types of effects: over time effects and instant effects. This allows for them to be consumed (consumables), while other item cannot be consumed, and for their effects to effect the entity stats. Over time effects duration are reduced by 1 per tick of the in game ticker. They will be removed when the duration reaches 0.
- Equipment will be serialized with item ids to allow for accurate saving and loading of game states when items have random stats attributed to their rarities.
- There are 8 rarities that will change what additional effects each item has, and how much the effects (additional and base) are increased by.
- To keep potions from becoming overpowered with additional healing, damage, defence, etc they will not be given any additional effects, as their own effects are strong enough. However they will be given the bonus stat increase from the rarity tier, so there is a difference between a common health potion and an exotic health potion.


### Test Suite 
- The test suite tests the public facing methods as they will call and use the other private facing methods. This means that these private facing methods will also be tested in tandem. It incldues verbose tests includings tests on the boundary values, the validity of inputs, and ensures that all public facing methods and private methods are working as intended. 
- Each suite has a set of helper functions to reduce the amount of code needed, but does not detract from the readability of the code.

### Command Line Interface
- The command line interface is where the game in played. Running the command line interface will allow the user to input commands, which will be handled accordingly by the command line interfaces process_command method. This will return descriptive error messages so that users will know what was wrong with their inputs. 
- Houses the game state variable through which interaction between files and objects are handled.
- It also contains the main function that will prompt for the commands in the terminal, the player can exit at any time by entering 'quit'.
- Allows for files to be piped/redirected in for inputs and will account for end of file errors.
- Finally is used so that goodbye message is always sent.

### Game State
- Manages time passing in game through ticks.
- The game state will house the current game grid of tiles, a list of the current entities, an entity id tracker, a boolean to determine if the map was already created, a turn tracker, and a boolean to determine the save status.
- Interacts with the other files and classes for the command line interface to protect sensitive information.
- Creates and resotres its own memento to follow Single Responsibility Principle.

### Game State Manager
- Gathers all immutable read-only mementos that are required for saving, Game State, Entities within active entity list, active Equipment Grid, and Tiles, by using their classes create_memento methods. Then utilizes JSON to save them to a file that will be used to load them.
- Handles loading mementos from files and uses the respective class method, restore, to restore to a game-ready object.
- Classes that have stats that change such as entity, grid, and game state will need the momentos created.
- Cleans and validates save data before calling restore functions to ensure game state is restored correctly and completely.
- Handles loading and saving from files as well as conversion to JSON from mementos. Calls other classes to create and to restore their own memento to follow Single Responsibility Principle.

### Command
- Commands are created as objects which allow for them to be run using .execute().
- Many commands, those that change gamestate or change files (for example, save), can be undone or redone using .undo() or .redo() respectively.
- Other commands that cannot be undone or redone will simply be passed on when it comes to undo/redo commands and history.
- Game state verification checks are done prior to the execution of the commands being undone or redone, so the reverification is redundant here. Before they are added to history all of the relevant variables are checked and preserved so that undoing or redoing can be done without errors.
- Few commands cannot be redone as they either do not change the game state or files, or they are either undo/redo.

### Command Manager
- Houses all universal functions that are useful when running commands.
- Manages command history allowing for undo and redo to function accurately to their proper history.
- Redos are cleared when undoable commands are executed to prevent issues with redoing something after it has already been used to manipulate something else.

### Entity State
- Houses all state classes and methods.
    - Ogres have a raging state, which means they need a different state machine that does not include fleeing. Instead it had raging with a new set of rules connecting defending, attacking, and raging.
- Currently three states for normal entities and the additional raging for ogres:
    - **Defending** - Entity is waiting for player to come into range.
    - **Attacking** - Entity is attempting to chase and attack player.
    - **Fleeing** - Entity is attempting to run away and escape player.
    - **Raging** - Entity will gain an attack buff and keeping attacking the player.
- Triggers for the states are:
    - **Defending** - Player out of speed range of entity.
    - **Attacking** - Player is within speed range of entity.
    - **Fleeing** - Entity has less than 25% of their max health remaining.
    - **Raging** - Entity has less than 50% and can become enraged.
- Each state is responsible to tell the manager when it is time to transition.
- Attacking and Fleeing AI movement use A* pathfinding.
- Currently moving and attacking are considered seperate actions, therefore an entity cannot move towards the player and attack on the same tick/turn.
- Entities that can become enraged:
    - Ogre

### Entity State Manager
- Houses all functions needed for entity state management.
- Transistions to new entity states, updates current state, and gets current state.
- Listens to the state to determine when to transition.
- Tick will evaluate environment and trigger the transistions based on findings.

### Dungeon Floor and Dungeon Generation
- Floors will be generated one at a time, with the previous floor beiong forgotten and unable to be traveled back to by the player.
- Dungeon gnereation will be done using Cellular Automata for a more natural cavernous look. It will need mutliple pass throughs as well as a flood-fill pruning for connectivity.
- Floors are populated by the dungeon_population_manager.py.
- Floors scale and become more difficult as the player progresses to give proper progression and also account for player's loot drops.
    - Harder enemies are chosen for higher floor numbers (Ogres + Skeletons).
    - 5% health, 3% attack, and 2% defence added per floor level to enemies (balance testing needed).
    - Higher floors yield better weapons as well (Legendaries + Exotics), this scales up to the 25th floor.

### HUD and UI
- Has necessary information about the player.
- Provides hints and aids player in navigating the map by providing the tiles available for the players movement as well as what entities they can attack.
- Dedicated start up and ending screen screen.
- 11x11 Viewport so that some enemies and part of larger maps will remain hidden from the player until they move.
- To see the full map you can use the map commamnd.
- There is a 10 line action log that will help the player see the history of what is occuring in-game.

### Dungeon Map Rendering
- Dungeon map is a 2D grid in an ASCII style.
- Terrain Symbols:
    - Wall: #
    - Floor: .
    - ShallowWater: ~
    - Forest: T
- Entity Symbols:
    - Warrior/Mage/Player: @
    - Goblin: G
    - Skeleton: S
    - Ogre: O
- Map Symbols
    - Entrance: <
    - Exit: >
    - Loot: $
    - Dead: X
    - Unknown/Error: ?

### Action Points and Enemy Turns
- Player base speed is 5 - Warrior/Mage
- Players turn will always happen before the enemies turn.
- Action points are granted to enemies when their speed reaches the players current speed (base speed + any speed buffs/debuffs)
    - For example: Goblins will have 1 action per turn with 1 surplus speed at player base, this surplus is tracked until it reaches player speed (base = 5). When this happens the goblin will be granted an additional action that turn.
    - Ogres and skeletons will have no actions on turn 1 due to player speed being higher than theirs (5 > 3 and 5 > 4 respectively).
- This allows for the player to increase their action economy with speed boosting items.
- Also allows for goblins to have a niche where they act more often than skeletons and ogres, making up for their weaker stats and atack range.
- Ogres enraged buff will now buff their speed to 5 so they act every turn, making them much more dangerous when enraged (NEEDS BALANCE TESTING).
- Makes speed debuff of terrain and frostbolt much more important.

### Other
- Values for entities, tiles, spells, equipment, grids, and game state are marked as private (__varname). To access this information x.getinfo() will return a immutable copy to prevent any of that private data from being public and able to be modified. When these do need to be changed, such as an entity losing health, it is handled within its own class.
- Mementos are snapshots of the current game state and include the information that is necessary to rebuild the object in its current state. These are immutable and do not expose the private fields as they use a dataclass that will then have the information copied into its fields.
- Gitignore ignores local files that are not necessary

### Multiplayer
- Multiplayer uses a server-authoritative TCP client-server setup.
- The server is responsible for maintaining and modifying the shared game state.
- Clients send requests to the server rather than directly modifying game state.
- The server runs on a separate thread from the hosting player's UI.
- Each client is given a server-side thread to allow the server to handle multiple connections.
- Thread locks are used to protect shared information and prevent race conditions.
- Network messages utilize JSON and have a 4-byte length prefix for reading. Max message size is 1 MB.
- Client ID and Player Entity ID will be the same for easier idetification between players on grid, UI, and in the chat.
- Commands given to navigate multiplayer lobbies and setup do not follow the standard gameplay command pattern rules and therefore do not use the existing command pattern. The command pattern is reserved for gameplay while these "commands" are used for network communication and other connection/multiplayer based management or uses.
- During the game there will be no undo command available as each players actions are final. Each game is forced into an Ironman style of play.
- UI will auto refresh making it clear to others when a player acts, when a new chat appears, or anytime the game state or lobby changes.
- During the game each player will be able to act in any order, allowing for easier trading/healing/movement. Enemies will have their turn after all players have acted.
- Enemy action points are calculated based on the average speed in the living party.
- Dead or disconnected users should not interfere with turn advancements.

### Known Issues and Future Improvements
- Game saves can become extremely large, especially if many commands are performed and the UNDO history is never reset.
    - Largest game save with fuzz based testing was ~2.35 GB
    - Potentially larger with the new additions since project-4 Git tag (SAVE/LOAD REFACTOR SHOULD BE CONSIDERED)
- Game balance may not be right currently, will need tweaking as development continues - NOT THE FOCUS CURRENTLY
    - Very luck dependent with item drops and additional stat benefits.
    - All unit spawn rates and drop rates should be considered.
    - All Rarity drop rates should be considered - Especially due to increase values  for testing purposes.
- Terminal size may detract from UI and gameplay experience.
- Future Additions:
    - [ ] Achievements
        - [ ] Achievements saved to local folder
        - [ ] Command to check all achievements earned
        - [ ] Command to check progress towards all achievements
        - [ ] Multiplayer achievement(s)
        - [ ] Display achievements counter when game is started
    - [x] Better Enemy AI
        - [x] Fleeing cannot reactivate until unit has attacked the player again
    - [ ] Game Balance
        - [x] Player Speed Nerf > Block random speed buffs on equipment as it messes with enemy turns
        - [ ] Enemies act as walls to block movement through them ?
        - [ ] Mana regen for mage for every action they take, besides casting (5-10) > Doubled when waiting
    - [ ] Additional player classes
        - [ ] Rogue
        - [ ] War Caster > More bulk + attack than a mage but little to no natural mana regen
        - [ ] Archer > Player Ranged attacker >> Player attack overhaul needed
        - [ ] Barbarian > With Rage
    - [ ] Additional enemy types 
        - [ ] Casters
        - [ ] More Martials
    - [ ] Additional equipment
        - [ ] Consumables
        - [ ] Standard Equipment
    - [ ] Additional spells
        - [ ] Support
        - [ ] Effect
        - [ ] Offensive
    - [ ] Additional terrain
    - [ ] Weather/Environmental conditions
    - [x] Proper Sign-Off Screen
    - [x] Multiplayer Core Gameplay
        - [x] Same terminal/device
        - [x] Different terminals/devices
        - [x] Game chat command
        - [x] UI describing allies classes and their symbol
            - [x] Symbol will be there client/entity ID for easy player identification on the grid and in chat
        - [x] UI auto refreshes upon non-local commands being called
        - [x] Lobby before game starts
    - [ ] Multiplayer Improvements
        - [ ] Allow for arrow keys to be used for quicker commands
        - [ ] Save/Load and memento functionality
        - [ ] Reconnection to active dungeon run
        - [ ] Network security
        - [ ] Balance changes
            - [ ] TBD
    - [ ] Mage
        - [ ] Spell List Command or Built-in spell list UI in both SP and MP
    - [ ] File Structure
        - [ ] Organize into packages
        - [ ] Clean equipment imports and usage

[Table of Contents](#table-of-contents)