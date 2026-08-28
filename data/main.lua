local constants = require("scripts/dink/constants")
local inventory = require("scripts/dink/inventory")
local port_state = require("scripts/dink/port_state")

function sol.main:on_started()
  port_state.initialize()

  local game = sol.game.load("save1.dat")

  game:set_starting_location("dink/001", "from_start")
  game:set_max_life(12)
  game:set_life(12)
  game:set_ability("sword", 0)
  game:set_ability("shield", 0)
  game:set_pause_allowed(false)

  function game:on_map_changed(map)
    local hero = game:get_hero()
    hero:set_tunic_sprite_id("hero/transparent_tunic")
    hero:set_walking_speed(constants.solarus_default_walking_speed)
    inventory.start_hud(game)
  end

  function game:on_command_pressed(command)
    if command == "item_1" then
      return inventory.use_equipped(game)
    elseif command == "pause" then
      return inventory.toggle_menu(game)
    end

    return false
  end

  game:start()
end

function sol.main:on_finished()
end
