program BadArrayIndex;
var
  nums: array[1..3] of integer;
begin
  nums[true] := 1;
end.

