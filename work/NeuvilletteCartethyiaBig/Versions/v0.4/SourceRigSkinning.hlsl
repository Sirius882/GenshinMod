Buffer<float4> NativeBones : register(t0);
// Four rows: pivot/parent, native indices, weights, source attachment/weight + arm rest cos/sin.
Buffer<float4> SourceRig : register(t1);
RWBuffer<float4> SourceBones : register(u0);

float3x3 IdentityRotation()
{
    return float3x3(1,0,0, 0,1,0, 0,0,1);
}

float3x3 RigidRotation(float3x3 value)
{
    float3 x = value[0], y = value[1];
    if (!all(isfinite(x)) || !all(isfinite(y)) || dot(x,x) < 1e-10)
        return IdentityRotation();
    x = normalize(x);
    y -= x * dot(x,y);
    if (dot(y,y) < 1e-10) return IdentityRotation();
    y = normalize(y);
    return float3x3(x,y,cross(x,y));
}

float3x3 NativeRotation(uint bone, uint rows)
{
    if (bone*3+2 >= rows) return IdentityRotation();
    return RigidRotation(float3x3(NativeBones[bone*3].xyz,
        NativeBones[bone*3+1].xyz, NativeBones[bone*3+2].xyz));
}

float3x3 DriverRotation(uint bone, uint rows)
{
    uint4 ids = (uint4)SourceRig[bone*4+1];
    float4 weights = SourceRig[bone*4+2];
    float3x3 result = (float3x3)0;
    [unroll] for (uint i=0; i<4; ++i)
        if (weights[i]>0) result += weights[i]*NativeRotation(ids[i],rows);
    float2 rest = SourceRig[bone*4+3].zw;
    if (dot(rest,rest) < 0.5) rest = float2(1,0);
    // Native deltas start at a different arm pose; align bases before animating.
    return mul(RigidRotation(result),float3x3(rest.x,-rest.y,0,
        rest.y,rest.x,0, 0,0,1));
}

float3x3 Rotation(uint bone, uint rows)
{
    float3x3 result=DriverRotation(bone,rows);
    float4 attachment=SourceRig[bone*4+3];
    if (attachment.x >= 0 && attachment.y > 0)
    {
        float3x3 relative=mul(DriverRotation((uint)attachment.x,rows),
            transpose(NativeRotation(31,rows)));
        // Fade upper-body attachment out before the free lower hem.
        result=mul(RigidRotation(lerp(IdentityRotation(),relative,saturate(attachment.y))),result);
    }
    return result;
}

[numthreads(64,1,1)]
void main(uint3 thread : SV_DispatchThreadID)
{
    uint bone=thread.x, metadataRows, nativeRows;
    SourceRig.GetDimensions(metadataRows);
    uint count=metadataRows/4;
    if (bone>=count) return;
    NativeBones.GetDimensions(nativeRows);
    float3x3 result=Rotation(bone,nativeRows);
    float3 translation=0;
    float commonScale=1;
    if (nativeRows>=96)
    {
        translation=float3(NativeBones[93].w,NativeBones[94].w,NativeBones[95].w);
        commonScale=length(NativeBones[93].xyz);
        if (!isfinite(commonScale) || commonScale<1e-6) commonScale=1;
        if (!all(isfinite(translation))) translation=0;
    }
    // Source pivots determine every bone length. Native translations never reshape the body.
    uint current=bone;
    [loop] for (uint depth=0; depth<64; ++depth)
    {
        float4 rest=SourceRig[current*4];
        int parent=(int)rest.w;
        if (parent<0 || parent>=(int)count) break;
        translation += commonScale*mul(Rotation((uint)parent,nativeRows)-Rotation(current,nativeRows),rest.xyz);
        current=(uint)parent;
    }
    result *= commonScale;
    SourceBones[bone*3] = float4(result[0],translation.x);
    SourceBones[bone*3+1] = float4(result[1],translation.y);
    SourceBones[bone*3+2] = float4(result[2],translation.z);
}
