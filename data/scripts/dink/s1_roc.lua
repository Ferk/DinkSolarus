local directions = require("scripts/dink/directions")
local player_state = require("scripts/dink/player_state")
local port_state = require("scripts/dink/port_state")
local speech = require("scripts/dink/speech")

local s1_roc = {}

local ROCK_CLOSED_X = 285
local ROCK_OPEN_X = 350
local ROCK_Y = 260
local ROCK_FRAME = "frame_3"
local ROCK_HARDBOX = {
  left = -64,
  top = -32,
  right = 40,
  bottom = 8,
}
local PUSH_REACH_X = 88
local PUSH_REACH_Y = 56

local function configure_hardbox(hardbox)
  hardbox:set_origin(-ROCK_HARDBOX.left, -ROCK_HARDBOX.top)
  hardbox:set_traversable_by("hero", false)
  hardbox:set_traversable_by("custom_entity", false)
  hardbox:set_can_traverse("hero", false)
  hardbox:set_can_traverse("custom_entity", false)

  if hardbox.set_modified_ground ~= nil then
    hardbox:set_modified_ground("wall")
  end

  return hardbox
end

local function sync_hardbox(hardbox, x, y)
  local _, _, layer = hardbox:get_position()
  hardbox:set_position(x, y, layer)
end

local function is_hero_close_enough(hero, rock)
  local hero_x, hero_y, hero_layer = hero:get_position()
  local rock_x, rock_y, rock_layer = rock:get_position()

  return hero_layer == rock_layer
      and math.abs(hero_x - rock_x) <= PUSH_REACH_X
      and math.abs(hero_y - rock_y) <= PUSH_REACH_Y
end

local function is_hero_on_push_side(hero, rock, facing_dink)
  local hero_x = hero:get_position()
  local rock_x = rock:get_position()

  return (facing_dink == 6 and hero_x < rock_x)
      or (facing_dink == 4 and hero_x > rock_x)
end

local function move_rock(rock, target_x, on_finished)
  local x = rock:get_position()
  local movement = sol.movement.create("straight")

  movement:set_angle(target_x > x and 0 or math.pi)
  movement:set_speed(30)
  movement:set_max_distance(math.abs(target_x - x))

  function movement:on_finished()
    local _, y, layer = rock:get_position()
    rock:set_position(target_x, y, layer)
    if on_finished ~= nil then
      on_finished()
    end
  end

  movement:start(rock)
end

function s1_roc.bind(map)
  local placement = port_state.get_flag("rock_placement")
  local rock_x = placement == 1 and ROCK_OPEN_X or ROCK_CLOSED_X
  local hardbox = map:get_entity("s1_roc_hardbox")
  local rock = map:get_entity("s1_roc")

  if rock == nil or hardbox == nil then
    return nil
  end

  local is_moving = false

  configure_hardbox(hardbox)
  rock:set_position(rock_x, ROCK_Y, 0)
  sync_hardbox(hardbox, rock_x, ROCK_Y)

  local sprite = rock:get_sprite()
  if sprite ~= nil then
    sprite:set_animation(ROCK_FRAME)
  end

  rock:set_traversable_by("hero", true)
  rock:set_traversable_by("custom_entity", true)
  rock:set_can_traverse("hero", true)
  rock:set_can_traverse("custom_entity", true)

  function rock:on_interaction()
    speech.say(map:get_hero(), "Hey, looks like there's an opening behind this rock.")
  end

  function rock:push()
    if is_moving then
      return true
    end

    local hero = map:get_hero()
    local strength = port_state.globals.strength or 3
    local facing_dink = directions.get_dink_direction(player_state.get_facing8())
    local current_placement = port_state.get_flag("rock_placement")

    if not is_hero_close_enough(hero, rock) then
      return false
    end

    if strength < 4 then
      speech.say(hero, "It's too heavy for me.\nIf I was a little stronger...")
      return true
    end

    if current_placement == 0 and facing_dink == 6 and is_hero_on_push_side(hero, rock, facing_dink) then
      is_moving = true
      hero:freeze()
      speech.say(hero, "It's .. it's moving...")
      move_rock(rock, ROCK_OPEN_X, function()
        sync_hardbox(hardbox, ROCK_OPEN_X, ROCK_Y)
        port_state.set_flag("rock_placement", 1)
        is_moving = false
        hero:unfreeze()
      end)
      return true
    end

    if current_placement == 1 and facing_dink == 4 and is_hero_on_push_side(hero, rock, facing_dink) then
      is_moving = true
      hero:freeze()
      speech.say(hero, "..heavy..heavy..")
      move_rock(rock, ROCK_CLOSED_X, function()
        sync_hardbox(hardbox, ROCK_CLOSED_X, ROCK_Y)
        port_state.set_flag("rock_placement", 0)
        is_moving = false
        hero:unfreeze()
      end)
      return true
    end

    speech.say(hero, "It won't budge from this angle.")
    return true
  end

  return rock
end

return s1_roc
