-- Command Bar, Edit mode: turns the uploaded model into ReplicatedStorage.Weapons.DaggerTool.
-- First insert the asset as ServerStorage.DaggerImport. A model only: no script gives it out or uses it yet.
-- Dagger space: +X tip, -Y cutting edge, origin in the middle of the grip.
local source = game.ServerStorage.DaggerImport
local weapons = game.ReplicatedStorage.Weapons
local dagger = source:GetPivot() * CFrame.Angles(0, math.pi, 0) -- Studio's import turns models half round

local tool = Instance.new("Tool")
tool.Name, tool.ToolTip, tool.CanBeDropped = "DaggerTool", "Pirate Dagger", false
local handle: MeshPart
for _, name in { "Hilt", "Hilt_Ink", "Blade", "Blade_Ink" } do
	local found = source:FindFirstChild("Dagger_" .. name .. ".001", true) or source:FindFirstChild("Dagger_" .. name, true)
	local part = found:Clone()
	part.Name = if name == "Hilt" then "Handle" else name
	part.Anchored, part.CanCollide, part.CanTouch, part.CanQuery, part.Massless = false, false, false, false, true
	part.Material = Enum.Material.SmoothPlastic
	part.CastShadow = part.TextureID ~= ""
	part.Color = if part.TextureID ~= "" then Color3.new(1, 1, 1) else Color3.fromRGB(28, 24, 38)
	part.Parent = tool
	if name == "Hilt" then
		handle = part
	else
		local joint = Instance.new("Weld")
		joint.Name, joint.Part0, joint.Part1 = name, handle, part
		joint.C0 = handle.CFrame:ToObjectSpace(part.CFrame)
		joint.Parent = handle
	end
end
-- Roblox's normal hold (arm forward) shows the blade upright. The small handle sits at the front of the fist:
-- 0.2 deeper, like the cutlass, the arm hid nearly all of it.
tool.Grip = handle.CFrame:ToObjectSpace(dagger * CFrame.fromMatrix(Vector3.new(0, 0.08, 0), Vector3.zAxis, Vector3.xAxis, Vector3.yAxis))

local old = weapons:FindFirstChild("DaggerTool")
if old then
	old:Destroy()
end
tool.Parent = weapons
source:Destroy()
game:GetService("ChangeHistoryService"):SetWaypoint("Build DaggerTool")
return #tool:GetChildren()
