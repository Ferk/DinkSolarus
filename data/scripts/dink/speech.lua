local speech = {}

local DEFAULT_COLOR = { 255, 245, 120 }
local SHADOW_COLOR = { 0, 0, 0 }
local BACKGROUND_COLOR = { 0, 0, 0, 160 }
local DINK_COLORS = {
  ["#"] = { 120, 255, 140 },
  ["0"] = { 220, 220, 220 },
  ["1"] = { 255, 255, 255 },
  ["2"] = { 255, 160, 160 },
  ["3"] = { 160, 255, 160 },
  ["4"] = { 255, 90, 90 },
  ["5"] = { 255, 180, 255 },
  ["6"] = { 255, 210, 100 },
  ["7"] = { 160, 210, 255 },
  ["8"] = { 255, 255, 160 },
  ["9"] = { 210, 210, 255 },
  ["%"] = { 160, 220, 255 },
}

local function get_screen_position(entity)
  local map = entity:get_map()
  local camera = map:get_camera()
  local x, y = entity:get_position()
  local camera_x, camera_y = camera:get_position()

  return x - camera_x, y - camera_y
end

local function get_duration(text)
  return math.max(1100, math.min(3600, 55 * #text))
end

local function split_lines(text)
  local lines = {}

  for line in string.gmatch(text, "([^\n]*)\n?") do
    if line ~= "" then
      lines[#lines + 1] = line
    end
  end

  if #lines == 0 then
    lines[1] = ""
  end

  return lines
end

local function parse_dink_color(text, fallback_color)
  local color_key = string.match(text, "^`(.)")

  if color_key ~= nil then
    return string.sub(text, 3), DINK_COLORS[color_key] or fallback_color
  end

  return text, fallback_color
end

function speech.say(entity, text, options)
  options = options or {}
  local font_size = options.font_size or 14
  local color
  text, color = parse_dink_color(text, options.color or DEFAULT_COLOR)
  local lines = split_lines(text)
  local line_spacing = options.line_spacing or 2
  local line_surfaces = {}
  local shadow_surfaces = {}
  local width = 0
  local height = 0

  local menu = {}

  for i, line in ipairs(lines) do
    line_surfaces[i] = sol.text_surface.create({
      font = "NotoSans-Regular",
      font_size = font_size,
      horizontal_alignment = "center",
      vertical_alignment = "top",
      color = color,
      text = line,
    })
    shadow_surfaces[i] = sol.text_surface.create({
      font = "NotoSans-Regular",
      font_size = font_size,
      horizontal_alignment = "center",
      vertical_alignment = "top",
      color = SHADOW_COLOR,
      text = line,
    })

    local line_width, line_height = line_surfaces[i]:get_size()
    width = math.max(width, line_width)
    height = height + line_height
    if i > 1 then
      height = height + line_spacing
    end
  end

  local y_offset = options.y_offset or 74
  local duration = options.duration or get_duration(text)
  local padding_x = options.padding_x or 6
  local padding_y = options.padding_y or 4

  function menu:on_command_pressed()
    return false
  end

  function menu:on_key_pressed()
    return false
  end

  function menu:on_draw(dst_surface)
    if not entity:exists() then
      return
    end

    local x, y = get_screen_position(entity)
    local text_top = y - y_offset - height
    dst_surface:fill_color(
      options.background_color or BACKGROUND_COLOR,
      x - math.floor(width / 2) - padding_x,
      text_top - padding_y,
      width + padding_x * 2,
      height + padding_y * 2
    )

    local draw_y = text_top
    for i, line_surface in ipairs(line_surfaces) do
      local _, line_height = line_surface:get_size()
      shadow_surfaces[i]:draw(dst_surface, x + 1, draw_y + 1)
      line_surface:draw(dst_surface, x, draw_y)
      draw_y = draw_y + line_height + line_spacing
    end
  end

  sol.menu.start(sol.main, menu, true)
  sol.timer.start(sol.main, duration, function()
    sol.menu.stop(menu)
    if options.on_finished ~= nil then
      options.on_finished()
    end
  end)

  return menu
end

function speech.say_stop(entity, text, options)
  options = options or {}
  local hero = entity:get_map():get_hero()
  local on_finished = options.on_finished

  hero:freeze()
  options.on_finished = function()
    hero:unfreeze()
    if on_finished ~= nil then
      on_finished()
    end
  end

  return speech.say(entity, text, options)
end

function speech.sequence(entries, options)
  options = options or {}
  local index = 1
  local hero = options.hero

  if options.blocking and hero ~= nil then
    hero:freeze()
  end

  local function finish()
    if options.blocking and hero ~= nil then
      hero:unfreeze()
    end
    if options.on_finished ~= nil then
      options.on_finished()
    end
  end

  local function next_line()
    local entry = entries[index]
    index = index + 1

    if entry == nil then
      finish()
      return
    end

    speech.say(entry.entity, entry.text, {
      duration = entry.duration,
      color = entry.color,
      font_size = entry.font_size,
      on_finished = next_line,
    })
  end

  next_line()
end

return speech
