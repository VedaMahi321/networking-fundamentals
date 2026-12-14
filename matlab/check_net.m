% Independent base-MATLAB checks: subnet arithmetic, VLSM and OSPF shortest paths.
ok = true;
% subnet 172.16.45.77/20
a = [172 16 45 77]; p = 20;
addr = sum(a .* [2^24 2^16 2^8 1]);
m = bitshift(2^32-1, 32-p); m = mod(m, 2^32);
net = bitand(addr, m); bc = net + 2^(32-p) - 1;
q = @(n) floor(mod(n ./ [2^24 2^16 2^8 1], 256));
fprintf('172.16.45.77/20 -> network %s, broadcast %s, hosts %d\n', ...
    mat2str(q(net)), mat2str(q(bc)), 2^(32-p)-2);
ok = ok && isequal(q(net), [172 16 32 0]) && isequal(q(bc), [172 16 47 255]);
% VLSM 192.168.10.0/24 for 100, 50, 20, 2, 2 hosts
need = [100 50 20 2 2]; base = 0; starts = zeros(size(need)); pre = zeros(size(need));
for i = 1:numel(need)
    pre(i) = 32 - ceil(log2(need(i) + 2)); sz = 2^(32 - pre(i));
    base = ceil(base / sz) * sz; starts(i) = base; base = base + sz;
end
disp([starts; pre]);
ok = ok && isequal(starts, [0 128 192 224 228]) && isequal(pre, [25 26 27 30 30]);
% OSPF: reference 100 Mbit/s
s = {'A','A','C','B','A','E'}; t = {'B','C','D','D','E','D'};
bw = [10e6 100e6 100e6 100e6 100e6 100e6];
G = graph(s, t, max(1, floor(100e6 ./ bw)));
d = distances(G, 'A');
names = G.Nodes.Name';
dB = d(strcmp(names, 'B')); dD = d(strcmp(names, 'D'));
fprintf('OSPF cost A->D = %d, A->B = %d\n', dD, dB);
ok = ok && dD == 2 && dB == 3;
if ok, disp('all checks passed'); else, error('check failed'); end
