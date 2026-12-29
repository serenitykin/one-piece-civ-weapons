-- Command Bar, Edit mode: turns the uploaded model into ReplicatedStorage.Weapons.FlintlockTool.
-- First insert the asset (id in assets/flintlock/README.md) as ServerStorage.FlintlockImport.
-- "Gun space" is the space of the exported file: +X muzzle, +Y up, +Z the side with the lock.
local SCALE = 0.72 -- owner, 2026-12-28: full size looked too big for the hand. An R6 arm is 2 studs long
local source = game.ServerStorage.FlintlockImport:Clone()
source:ScaleTo(source:GetScale() * SCALE)
local weapons = game.ReplicatedStorage.Weapons
local C = require(weapons.Flintlock:Clone())
local gun = source:GetPivot() * CFrame.Angles(0, math.pi, 0) -- Studio's import turns models half round
local PINS = {
	Hammer = Vector3.new(0.2376, 0.3608, 0.2508),
	Frizzen = Vector3.new(0.88, 0.418, 0.2508),
	Trigger = Vector3.new(0.3168, 0.1936, 0),
}

local tool = Instance.new("Tool")
tool.Name = "FlintlockTool"
local function piece(from: string, name: string): MeshPart
	local part = source:FindFirstChild(from .. ".001", true):Clone()
	part.Name = name
	part.Anchored, part.CanCollide, part.CanTouch, part.CanQuery, part.Massless = false, false, false, false, true
	part.Material = Enum.Material.SmoothPlastic
	part.CastShadow = part.TextureID ~= ""
	part.Color = if part.TextureID ~= "" then Color3.new(1, 1, 1) else Color3.fromRGB(28, 24, 38)
	part.Parent = tool
	return part
end
local function weld(a: BasePart, b: BasePart, at: CFrame, name: string): Weld
	local joint = Instance.new("Weld")
	joint.Name, joint.Part0, joint.Part1 = name, a, b
	joint.C0, joint.C1 = a.CFrame:ToObjectSpace(at), b.CFrame:ToObjectSpace(at)
	joint.Parent = a
	return joint
end

local handle = piece("Flintlock", "Handle")
weld(handle, piece("Flintlock_Ink", "HandleInk"), handle.CFrame, "Ink")
for name, pin in PINS do
	local part = piece("Flintlock_" .. name, name)
	weld(part, piece("Flintlock_" .. name .. "_Ink", name .. "Ink"), part.CFrame, "Ink")
	local joint = weld(handle, part, gun * CFrame.new(pin * SCALE), name .. "Turn")
	joint:SetAttribute("Pin", joint.C0)
	joint.C0 *= CFrame.Angles(0, 0, -math.rad(C.turns[name][1]))
end
local muzzle = Instance.new("Attachment")
muzzle.Name = "Muzzle"
muzzle.CFrame = handle.CFrame:ToObjectSpace(gun * CFrame.new(Vector3.new(2.0768, 0.4752, 0) * SCALE))
muzzle.Parent = handle
-- The hand looks along the barrel (-Z) with the lock on its right.
local hand = gun * CFrame.fromMatrix(Vector3.new(-0.358, -0.2376, 0) * SCALE, Vector3.zAxis, Vector3.yAxis, -Vector3.xAxis)
tool.Grip = handle.CFrame:ToObjectSpace(hand)

local old = weapons:FindFirstChild("FlintlockTool")
if old then
	old:Destroy()
end
tool.Parent = weapons
source:Destroy()
game:GetService("ChangeHistoryService"):SetWaypoint("Build FlintlockTool")
return #tool:GetChildren()
