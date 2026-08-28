local port_state = require("scripts/dink/port_state")
local speech = require("scripts/dink/speech")

local inventory = {}

local ITEMS = {
  ["item-pig"] = {
    name = "Pig Feed",
    sprite = "items/pig_feed_icon",
    animation = "frame_2",
    use = function(game)
      local map = game:get_map()
      local hero = map:get_hero()

      if port_state.globals.pig_story == 0 and map:get_id() == "dink/001" then
        speech.say(hero, "The pigs aren't here yet.")
      else
        speech.say(hero, "Come on pigs, eat!")
      end
    end,
  },
}

local hud_menu
local inventory_menu

local function get_item(id)
  return ITEMS[id]
end

function inventory.has(id)
  return port_state.inventory.items[id] == true
end

function inventory.add(id)
  if get_item(id) == nil then
    error("Unknown inventory item: " .. id)
  end

  if not inventory.has(id) then
    port_state.inventory.items[id] = true
    port_state.inventory.order[#port_state.inventory.order + 1] = id
  end

  if port_state.inventory.equipped_item == nil then
    port_state.inventory.equipped_item = id
  end
end

function inventory.equip(id)
  if inventory.has(id) then
    port_state.inventory.equipped_item = id
    return true
  end

  return false
end

function inventory.use_equipped(game)
  local id = port_state.inventory.equipped_item
  local item = id ~= nil and get_item(id) or nil

  if item == nil then
    speech.say(game:get_map():get_hero(), "I don't have anything to use.")
    return true
  end

  item.use(game)
  return true
end

local function draw_item_icon(dst_surface, id, x, y)
  local item = get_item(id)

  if item == nil then
    return
  end

  local sprite = sol.sprite.create(item.sprite)
  sprite:set_animation(item.animation)
  sprite:draw(dst_surface, x, y)
end

function inventory.start_hud(game)
  if hud_menu ~= nil then
    sol.menu.stop(hud_menu)
  end

  hud_menu = {}

  function hud_menu:on_command_pressed()
    return false
  end

  function hud_menu:on_key_pressed()
    return false
  end

  function hud_menu:on_draw(dst_surface)
    local equipped = port_state.inventory.equipped_item

    dst_surface:fill_color({ 0, 0, 0, 130 }, 8, 404, 48, 48)
    dst_surface:fill_color({ 230, 210, 110, 180 }, 8, 404, 48, 1)
    dst_surface:fill_color({ 230, 210, 110, 180 }, 8, 451, 48, 1)
    dst_surface:fill_color({ 230, 210, 110, 180 }, 8, 404, 1, 48)
    dst_surface:fill_color({ 230, 210, 110, 180 }, 55, 404, 1, 48)

    if equipped ~= nil then
      draw_item_icon(dst_surface, equipped, 32, 436)
    end
  end

  sol.menu.start(game, hud_menu, false)
end

function inventory.toggle_menu(game)
  if inventory_menu ~= nil then
    sol.menu.stop(inventory_menu)
    inventory_menu = nil
    return true
  end

  inventory_menu = {}

  function inventory_menu:on_command_pressed(command)
    if command == "pause" or command == "action" then
      inventory.toggle_menu(game)
      return true
    end

    return false
  end

  function inventory_menu:on_key_pressed(key)
    if key == "escape" or key == "i" then
      inventory.toggle_menu(game)
      return true
    end

    return false
  end

  function inventory_menu:on_draw(dst_surface)
    dst_surface:fill_color({ 0, 0, 0, 190 }, 126, 92, 388, 292)
    dst_surface:fill_color({ 230, 210, 110, 210 }, 126, 92, 388, 1)
    dst_surface:fill_color({ 230, 210, 110, 210 }, 126, 383, 388, 1)
    dst_surface:fill_color({ 230, 210, 110, 210 }, 126, 92, 1, 292)
    dst_surface:fill_color({ 230, 210, 110, 210 }, 513, 92, 1, 292)

    for index, id in ipairs(port_state.inventory.order) do
      local x = 176 + ((index - 1) % 5) * 64
      local y = 160 + math.floor((index - 1) / 5) * 64

      if id == port_state.inventory.equipped_item then
        dst_surface:fill_color({ 255, 235, 120, 90 }, x - 24, y - 40, 48, 48)
      end
      draw_item_icon(dst_surface, id, x, y)
    end
  end

  sol.menu.start(game, inventory_menu, true)
  return true
end

return inventory
