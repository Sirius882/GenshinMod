Buffer<float4> NativeBones : register(t0);
// shortcut: native cape contacts stay at the original cape; add a hair collision solver if game motions still penetrate.
Buffer<float4> BraidTransforms : register(t1);
RWBuffer<float4> BraidBones : register(u0);

float4x4 loadBone(uint bone)
{
    return float4x4(NativeBones[bone * 3], NativeBones[bone * 3 + 1],
                    NativeBones[bone * 3 + 2], float4(0, 0, 0, 1));
}

float4x4 loadTransform(uint firstRow)
{
    return float4x4(BraidTransforms[firstRow], BraidTransforms[firstRow + 1],
                    BraidTransforms[firstRow + 2], BraidTransforms[firstRow + 3]);
}

float4x4 inverseAffine(float4x4 value, float determinant)
{
    float3 a = value[0].xyz, b = value[1].xyz, c = value[2].xyz;
    float3x3 inverse = transpose(float3x3(cross(b, c), cross(c, a), cross(a, b))) / determinant;
    float3 offset = -mul(inverse, float3(value[0].w, value[1].w, value[2].w));
    return float4x4(float4(inverse[0], offset.x), float4(inverse[1], offset.y),
                    float4(inverse[2], offset.z), float4(0, 0, 0, 1));
}

[numthreads(64, 1, 1)]
void main(uint3 thread : SV_DispatchThreadID)
{
    uint bone = thread.x;
    if (bone >= 128) return;
    uint rows;
    NativeBones.GetDimensions(rows);
    float4x4 result = float4x4(1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1);
    if (bone < 118)
    {
        if (bone * 3 + 2 < rows) result = loadBone(bone);
    }
    else if (rows >= 216)
    {
        float4x4 head = loadBone(7);
        float4x4 attachment = loadBone(71);
        float determinant = dot(attachment[0].xyz, cross(attachment[1].xyz, attachment[2].xyz));
        result = head;
        if (isfinite(determinant) && abs(determinant) > 0.00000001)
        {
            uint side = (bone - 118) / 5;
            uint source = 58 + (bone - 118) % 5;
            float4x4 relative = mul(inverseAffine(attachment, determinant), loadBone(source));
            float4x4 local = mul(mul(loadTransform(side * 8), relative), loadTransform(side * 8 + 4));
            float4x4 candidate = mul(head, local);
            if (all(isfinite(candidate[0])) && all(isfinite(candidate[1])) && all(isfinite(candidate[2])))
                result = candidate;
        }
    }
    BraidBones[bone * 3] = result[0];
    BraidBones[bone * 3 + 1] = result[1];
    BraidBones[bone * 3 + 2] = result[2];
}
