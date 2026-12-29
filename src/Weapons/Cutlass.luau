--!strict
-- The cutlass's numbers and swings, shared by server and clients. First guesses for playtesting.
-- Click, click, click: two quick slashes and a heavy chop. Hitting nothing costs a pause.
local rad = math.rad

-- Sword space: +X tip, -Y cutting edge, origin in the middle of the grip.
local function sword(tip: Vector3, edge: Vector3): CFrame
	local x = tip.Unit
	local y = -(edge - x * edge:Dot(x)).Unit
	return CFrame.fromMatrix(Vector3.zero, x, y, x:Cross(y))
end

-- Rotation taking a hanging arm or leg onto a direction. All poses are in root space, forward = -Z.
local function limb(x: number, y: number, z: number): CFrame
	local d = Vector3.new(x, y, z).Unit
	local axis = Vector3.new(0, -1, 0):Cross(d)
	if axis.Magnitude < 1e-4 then
		return CFrame.identity
	end
	return CFrame.fromAxisAngle(axis.Unit, math.acos(math.clamp(-d.Y, -1, 1)))
end

local function v(x: number, y: number, z: number): Vector3
	return Vector3.new(x, y, z)
end

local function body(yaw: number, pitch: number, forward: number, low: number): CFrame
	return CFrame.new(0, -low, -forward) * CFrame.Angles(0, rad(yaw), 0) * CFrame.Angles(rad(pitch), 0, 0)
end

local stand = { leftLeg = limb(-0.3, -1, -0.55), rightLeg = limb(0.3, -1, 0.55) }
local function pose(torso: CFrame, arm: CFrame, blade: CFrame, left: CFrame): any
	return { torso = torso, head = CFrame.identity, rightArm = arm, leftArm = left, sword = blade, leftLeg = stand.leftLeg, rightLeg = stand.rightLeg }
end

local Cutlass = {
	name = "Cutlass",
	-- windup, cut (the blade is dangerous), recover = seconds. Only the chop pushes, or a
	-- runner would fly out of reach of the next slash. half = degrees to each side of straight ahead.
	swings = {
		{ -- from the right shoulder down to the left hip
			windup = 0.17, cut = 0.12, recover = 0.14, damage = 8, push = 1, step = 24, half = 70, warn = true,
			wind = pose(body(-42, 0, -0.1, 0.1), limb(0.9, 0.75, 0.25), sword(v(0.55, 0.7, 0.5), v(0.4, -0.1, -0.9)), limb(-0.3, -0.35, -0.9)),
			mid = pose(body(5, -5, 0.35, 0.2), limb(0.15, 0.15, -1), sword(v(0.15, 0.1, -1), v(-0.85, -0.5, 0)), limb(-0.6, -0.6, -0.2)),
			after = pose(body(40, -10, 0.4, 0.25), limb(-0.7, -0.45, -0.6), sword(v(-0.9, -0.4, 0.15), v(-0.1, -0.4, 0.9)), limb(-0.6, -0.6, 0.5)),
		},
		{ -- back across, from the left up to the right
			windup = 0.13, cut = 0.12, recover = 0.16, damage = 8, push = 1, step = 24, half = 70, warn = false,
			wind = pose(body(48, -6, 0.2, 0.2), limb(-0.75, -0.1, -0.6), sword(v(-0.85, 0.05, 0.5), v(-0.5, 0, -0.85)), limb(-0.6, -0.6, 0.4)),
			mid = pose(body(4, -3, 0.4, 0.15), limb(0.1, 0, -1), sword(v(0, 0.1, -1), v(0.95, 0.25, 0)), limb(-0.6, -0.5, 0.2)),
			after = pose(body(-42, 2, 0.35, 0.1), limb(0.95, 0.25, -0.25), sword(v(0.85, 0.35, 0.4), v(-0.35, 0.1, 0.9)), limb(-0.4, -0.4, -0.8)),
		},
		{ -- both hands, over the head and straight down
			windup = 0.32, cut = 0.11, recover = 0.42, damage = 14, push = 42, step = 30, half = 45, warn = true,
			wind = pose(body(-8, 14, -0.3, -0.1), limb(0.05, 1, -0.05), sword(v(0, 0.35, 0.95), v(0, 0.95, -0.35)), limb(0.35, 1, -0.05)),
			mid = pose(body(0, -8, 0.5, 0.2), limb(-0.1, 0.45, -0.9), sword(v(0, 0.55, -0.85), v(0, -0.85, -0.55)), limb(0.35, 0.45, -0.9)),
			after = pose(body(4, -30, 0.8, 0.6), limb(-0.15, -0.5, -0.85), sword(v(0, -0.35, -0.95), v(0, -0.95, 0.35)), limb(0.35, -0.5, -0.85)),
		},
	} :: { any },
	-- Arm relaxed at the side, blade low and outwards: natural, and the player's own camera sees all of it.
	-- The blade must never fold back along the arm; that looks like a broken wrist (owner).
	carry = pose(CFrame.identity, limb(0.25, -0.96, -0.12), sword(v(0.75, -0.42, -0.6), v(0.25, -0.96, -0.12)), limb(0, -1, 0)),

	reach = 6.5, -- studs from body to body
	chained = 2, -- the second and third reach this much further: a cut runner must not slip out of the combo
	lunge = 5, -- extra step for every stud the target is further than 4 away
	height = 7.5, -- a jumping runner this much higher is still hit
	chain = 0.55, -- the next slash must follow within this time, or it starts at the first again
	missed = 0.4, -- extra pause after hitting nothing
	finished = 0.25, -- extra pause after the chop
	assist = 10, -- turns to somebody this near, if they are this close to the mouse direction
	assistAngle = 60,
	follow = 110, -- a swing keeps turning after the one it was aimed at, at most this many degrees

	-- Existing game rule: players are not hurt by each other until the fighting rules are decided.
	hurtsPlayers = false,
	jitter = 0.12, -- allowance for network timing

	blade = { 0.7, 3.45 }, -- where the cutting part begins and ends, in sword space
	offset = -0.2, -- the grip goes through the fist, this far inside the end of the arm
}

function Cutlass.length(index: number): number
	local s = Cutlass.swings[index]
	return s.windup + s.cut + s.recover
end

-- Where a swing goes now: after its target, unless that one got round behind the fighter.
function Cutlass.towards(root: BasePart, dir: Vector3, target: BasePart?): Vector3
	if target and target:IsDescendantOf(workspace) then
		local to = (target.Position - root.Position) * Vector3.new(1, 0, 1)
		if to.Magnitude > 0.5 and to.Unit:Dot(dir) > math.cos(rad(Cutlass.follow)) then
			return to.Unit
		end
	end
	return dir
end

local KEYS = { "torso", "head", "rightArm", "leftArm", "sword", "leftLeg", "rightLeg" }
-- wrist = the sword turns with the hand (winding up, coming back). Otherwise it keeps to the line of the cut.
function Cutlass.blend(a: any, b: any, share: number, wrist: boolean?): any
	local out = {}
	for _, key in KEYS do
		out[key] = a[key]:Lerp(b[key], share)
	end
	if wrist then
		out.sword = out.rightArm * (a.rightArm:Inverse() * a.sword):Lerp(b.rightArm:Inverse() * b.sword, share)
	end
	return out
end

-- The carrying pose with the arm swung forwards or back while walking.
function Cutlass.sway(angle: number): any
	local out = table.clone(Cutlass.carry)
	out.rightArm = CFrame.Angles(angle, 0, 0) * out.rightArm
	out.sword = CFrame.Angles(angle * 0.6, 0, 0) * out.sword
	return out
end

-- The sword in the arm's own space.
function Cutlass.inArm(p: any): CFrame
	local turn = p.rightArm:Inverse() * p.sword
	local along = math.abs(turn.XVector.Y) -- a blade in line with the arm sits further out, so the hand holds the grip and not the cup
	return CFrame.new(0, -1 - Cutlass.offset - 0.3 * along, 0) * turn
end

-- The sword in root space, worked out from the pose alone (R6 shoulder at 1, 0.5, 0).
function Cutlass.inRoot(p: any): CFrame
	return CFrame.new(p.torso * Vector3.new(1, 0.5, 0)) * p.rightArm * CFrame.new(0.5, -0.5, 0) * Cutlass.inArm(p)
end

-- What Tool.Grip needs so that Roblox's normal hold (arm forward) shows the blade upright.
Cutlass.hand = CFrame.fromMatrix(Vector3.new(0, Cutlass.offset, 0), Vector3.zAxis, Vector3.xAxis, Vector3.yAxis)

return Cutlass
