local inventory = require("scripts/dink/inventory")
local port_state = require("scripts/dink/port_state")
local depth = require("scripts/dink/depth")
local speech = require("scripts/dink/speech")

local s1_sack = {}

function s1_sack.bind(map)
  local sack = map:get_entity("pig_feed_sack")
  if sack == nil then
    return nil
  end

  if port_state.get_flag("picked_pig_feed") == 1 then
    sack:set_enabled(false)
    return nil
  end

  local picked_up = false
  local sprite = sack:get_sprite()

  if sprite ~= nil then
    sprite:set_animation("frame_12")
  end
  depth.register(sack)
  sack:set_traversable_by("hero", true)
  sack:set_traversable_by("custom_entity", true)
  sack:set_can_traverse("hero", true)
  sack:set_can_traverse("custom_entity", true)

  local function pick_up()
    if picked_up then
      return true
    end

    picked_up = true
    inventory.add("item-pig")
    inventory.equip("item-pig")
    port_state.set_flag("picked_pig_feed", 1)
    speech.say(map:get_hero(), "I now have a sack of pig feed.")
    sack:remove()
    return true
  end

  function sack:on_interaction()
    return pick_up()
  end

  function sack:on_collision_entity(other)
    if other:get_type() == "hero" then
      pick_up()
    end
  end

  if sack.add_collision_test ~= nil then
    sack:add_collision_test("overlapping", function(_, other)
      if other:get_type() == "hero" then
        pick_up()
      end
    end)
  end

  return sack
end

return s1_sack
