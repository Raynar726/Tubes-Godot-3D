using Godot;

public partial class PlayerController : CharacterBody3D
{
    [Export] public float WalkSpeed = 3.0f;
    [Export] public float SprintSpeed = 5.0f;
    [Export] public float JumpVelocity = 3.8f;
    [Export] public float MouseSensitivity = 0.0025f;
    [Export] public float InteractDistance = 2.0f;

    private Camera3D _camera;
    private RayCast3D _interactRay;
    private float _gravity;
    private float _cameraPitch = 0.0f;

    public override void _Ready()
    {
        _gravity = ProjectSettings.GetSetting("physics/3d/default_gravity").AsSingle();
        _camera = GetNode<Camera3D>("Camera3D");
        _interactRay = GetNode<RayCast3D>("Camera3D/InteractRay");
        _interactRay.TargetPosition = new Vector3(0.0f, 0.0f, -InteractDistance);
        _interactRay.Enabled = true;
		_interactRay.CollideWithAreas = true;

        Input.MouseMode = Input.MouseModeEnum.Captured;
    }

    public override void _UnhandledInput(InputEvent @event)
    {
        if (@event.IsActionPressed("ui_cancel"))
        {
            Input.MouseMode = Input.MouseMode == Input.MouseModeEnum.Captured
                ? Input.MouseModeEnum.Visible
                : Input.MouseModeEnum.Captured;
            return;
        }

        if (@event is InputEventMouseMotion mouseMotion && Input.MouseMode == Input.MouseModeEnum.Captured)
        {
            RotateY(-mouseMotion.Relative.X * MouseSensitivity);
            _cameraPitch = Mathf.Clamp(
                _cameraPitch - mouseMotion.Relative.Y * MouseSensitivity,
                Mathf.DegToRad(-85.0f),
                Mathf.DegToRad(85.0f)
            );
            _camera.Rotation = new Vector3(_cameraPitch, 0.0f, 0.0f);
        }

        if (@event.IsActionPressed("interact") && Input.MouseMode == Input.MouseModeEnum.Captured)
        {
            TryInteract();
        }
    }

    public override void _PhysicsProcess(double delta)
    {
        float dt = (float)delta;
        Vector3 velocity = Velocity;

        if (!IsOnFloor())
        {
            velocity.Y -= _gravity * dt;
        }

        if (Input.IsActionJustPressed("jump") && IsOnFloor())
        {
            velocity.Y = JumpVelocity;
        }

        float currentSpeed = Input.IsActionPressed("sprint") ? SprintSpeed : WalkSpeed;
        Vector2 inputDir = Input.GetVector("move_left", "move_right", "move_forward", "move_backward");
        Vector3 direction = (Transform.Basis * new Vector3(inputDir.X, 0.0f, inputDir.Y)).Normalized();

        if (direction != Vector3.Zero)
        {
            velocity.X = direction.X * currentSpeed;
            velocity.Z = direction.Z * currentSpeed;
        }
        else
        {
            velocity.X = Mathf.MoveToward(Velocity.X, 0.0f, currentSpeed);
            velocity.Z = Mathf.MoveToward(Velocity.Z, 0.0f, currentSpeed);
        }

        Velocity = velocity;
        MoveAndSlide();
    }

    private void TryInteract()
    {
        if (_interactRay.IsColliding() && _interactRay.GetCollider() is Node hitNode)
        {
            GD.Print($"[Interaksi] Mengenai objek: {hitNode.Name}");
        }
        else
        {
            GD.Print("[Interaksi] Tidak ada objek dalam jarak 2,0 m.");
        }
    }
}