ByteAddressBuffer NativeMouth : register(t0);
ByteAddressBuffer NeutralMouth : register(t1);
Buffer<float4> MouthMap : register(t2);
RWByteAddressBuffer AnimatedPosition : register(u0);

float3 displacement(uint vertex)
{
    return asfloat(NativeMouth.Load3(vertex * 40)) - asfloat(NeutralMouth.Load3(vertex * 40));
}

[numthreads(64, 1, 1)]
void main(uint3 thread : SV_DispatchThreadID)
{
    uint rows;
    MouthMap.GetDimensions(rows);
    uint entry = thread.x;
    if (entry >= rows / 3) return;
    uint nativeBytes, neutralBytes, outputBytes;
    NativeMouth.GetDimensions(nativeBytes);
    NeutralMouth.GetDimensions(neutralBytes);
    AnimatedPosition.GetDimensions(outputBytes);
    if (nativeBytes != 35080 || neutralBytes != 35080 || outputBytes != 3143520) return;
    uint4 ids = (uint4)MouthMap[entry * 3];
    if (ids.x >= 78588 || any(ids.yzw >= 877)) return;
    float3 weights = MouthMap[entry * 3 + 1].xyz;
    float3 scale = MouthMap[entry * 3 + 2].xyz;
    float3 drift = (displacement(130) + displacement(239) + displacement(463)) / 3;
    float3 change = displacement(ids.y) * weights.x + displacement(ids.z) * weights.y
                    + displacement(ids.w) * weights.z - drift;
    change = float3(-change.z, -change.x, change.y) * scale;
    if (!all(isfinite(change)) || length(change) > 0.12) return;
    uint offset = ids.x * 40;
    float3 position = asfloat(AnimatedPosition.Load3(offset));
    // shortcut: retain accepted rest normals; revisit shading if extreme speech exposes artifacts.
    AnimatedPosition.Store3(offset, asuint(position + change));
}
