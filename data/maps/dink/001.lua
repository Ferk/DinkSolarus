local map = ...
local directions = require("scripts/dink/directions")
local depth = require("scripts/dink/depth")
local inventory = require("scripts/dink/inventory")
local player_state = require("scripts/dink/player_state")
local port_state = require("scripts/dink/port_state")
local screen001_static = require("scripts/dink/screen001_static")
local s1_h1_m = require("scripts/dink/s1_h1_m")
local s1_sack = require("scripts/dink/s1_sack")
local speech = require("scripts/dink/speech")

local dink_visual
local last_x
local last_y
local last_direction8 = directions.default_solarus8

local function set_dink_visual_animation(animation, direction8)
  local sprite = dink_visual:get_sprite()
  local animation_name = animation .. "_" .. direction8

  if sprite:get_animation() ~= animation_name then
    sprite:set_animation(animation_name)
  end
  sprite:set_direction(0)
end

local function update_dink_visual()
  local hero = map:get_hero()
  local x, y, layer = hero:get_position()

  if dink_visual == nil then
    dink_visual = map:create_custom_entity({
      name = "dink_visual",
      layer = layer,
      x = x,
      y = y,
      width = 16,
      height = 16,
      direction = 0,
      sprite = "hero/dink8",
    })
    dink_visual:set_traversable_by("hero", true)
    dink_visual:set_traversable_by("custom_entity", true)
    dink_visual:set_can_traverse("hero", true)
    dink_visual:set_can_traverse("custom_entity", true)
    depth.register(dink_visual)
  else
    dink_visual:set_position(x, y, layer)
  end

  if last_x ~= nil and last_y ~= nil then
    local dx = x - last_x
    local dy = y - last_y

    if dx ~= 0 or dy ~= 0 then
      last_direction8 = directions.from_delta(dx, dy)
      player_state.set_facing8(last_direction8)
      player_state.set_moving(true)
      set_dink_visual_animation("walking", last_direction8)
    else
      player_state.set_moving(false)
      set_dink_visual_animation("stopped", last_direction8)
    end
  end

  last_x = x
  last_y = y
  depth.update(map)
  sol.timer.start(map, 20, update_dink_visual)
end

local function spawn_test_fireball()
  local hero = map:get_hero()
  local direction8 = player_state.get_facing8()
  local x, y, layer = hero:get_position()
  local offset_x, offset_y = directions.get_spawn_offset(direction8)

  local projectile = map:create_custom_entity({
    layer = layer,
    x = x + offset_x,
    y = y + offset_y,
    width = 16,
    height = 16,
    direction = 0,
    sprite = "hero/fireball8",
  })
  projectile:set_traversable_by("hero", true)
  projectile:set_traversable_by("custom_entity", true)
  projectile:set_can_traverse("hero", true)
  projectile:set_can_traverse("custom_entity", true)
  projectile:get_sprite():set_animation("flying_" .. direction8)

  local movement = sol.movement.create("straight")
  movement:set_angle(directions.get_projectile_angle(direction8))
  movement:set_speed(180)
  movement:set_max_distance(240)

  function movement:on_finished()
    projectile:remove()
  end

  function movement:on_obstacle_reached()
    projectile:remove()
  end

  movement:start(projectile)
end

function map:on_started()
  print("Entered Dink map 001: Dink's house.")
  last_direction8 = directions.dink_to_solarus8[4]
  player_state.set_facing8(last_direction8)
  screen001_static.configure(map)
  s1_h1_m.bind(map)
  s1_sack.bind(map)
  update_dink_visual()
  depth.update(map)
end

function map:on_command_pressed(command)
  if command == "attack" then
    spawn_test_fireball()
    return true
  end

  return false
end

function map:on_key_pressed(key)
  if key == "space" then
    spawn_test_fireball()
    return true
  elseif key == "i" then
    return inventory.toggle_menu(map:get_game())
  elseif key == "s" then
    port_state.globals.strength = 4
    speech.say(map:get_hero(), "Prototype: strength set to 4.")
    return true
  end
end
