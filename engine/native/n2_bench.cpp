// Native C++20 N2 benchmark engine: DCSR loader, Dijkstra baseline, and
// exact Contraction Hierarchies (preprocess + bidirectional upward query).
// Built as part of Trí's Phase 8 N2 deliverable; no external dependencies.

#include <algorithm>
#include <chrono>
#include <cstdint>
#include <cstring>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <limits>
#include <queue>
#include <sstream>
#include <stdexcept>
#include <string>
#include <utility>
#include <vector>

#ifdef _WIN32
#ifndef NOMINMAX
#define NOMINMAX
#endif
#include <windows.h>
#include <psapi.h>
#else
#include <sys/resource.h>
#endif

namespace {

using W = int64_t;
constexpr W INF = std::numeric_limits<W>::max() / 4;

struct CSR {
    uint32_t n = 0;
    uint32_t m = 0;
    std::vector<uint64_t> offsets;
    std::vector<uint32_t> targets;
    std::vector<W> weights;
};

struct Edge {
    uint32_t to;
    W w;
};

struct Stats {
    uint64_t popped = 0;
    uint64_t settled = 0;
    uint64_t relaxed = 0;
};

[[noreturn]] void fail(const std::string& message) {
    throw std::runtime_error(message);
}

template <typename T>
T read_pod(std::ifstream& in) {
    T value{};
    in.read(reinterpret_cast<char*>(&value), sizeof(T));
    if (!in) fail("truncated DCSR file");
    return value;
}

uint64_t file_size_bytes(const std::string& path) {
    std::ifstream in(path, std::ios::binary | std::ios::ate);
    if (!in) fail("cannot open " + path);
    return static_cast<uint64_t>(in.tellg());
}

CSR load_dcsr(const std::string& path) {
    std::ifstream in(path, std::ios::binary);
    if (!in) fail("cannot open " + path);
    const uint64_t expected_file_size = file_size_bytes(path);

    char magic[4];
    in.read(magic, 4);
    if (!in || std::memcmp(magic, "DCSR", 4) != 0) fail("bad DCSR magic");
    const uint16_t version = read_pod<uint16_t>(in);
    const uint16_t flags = read_pod<uint16_t>(in);
    const uint64_t n = read_pod<uint64_t>(in);
    const uint64_t m = read_pod<uint64_t>(in);
    const uint64_t meta_len = read_pod<uint64_t>(in);
    if (version != 1 || flags != 0) fail("unsupported DCSR version/flags");
    if (n == 0 || n > std::numeric_limits<uint32_t>::max() ||
        m > std::numeric_limits<uint32_t>::max()) {
        fail("DCSR node/edge count out of range");
    }
    const uint64_t expected_size =
        32ull + meta_len + (n + 1ull) * 8ull + m * 4ull + m * 8ull;
    if (expected_file_size != expected_size) fail("DCSR size does not match header");

    std::string meta(static_cast<size_t>(meta_len), '\0');
    if (meta_len > 0) in.read(meta.data(), static_cast<std::streamsize>(meta_len));
    if (!in) fail("truncated DCSR metadata");

    CSR g;
    g.n = static_cast<uint32_t>(n);
    g.m = static_cast<uint32_t>(m);
    g.offsets.resize(static_cast<size_t>(n) + 1);
    g.targets.resize(static_cast<size_t>(m));
    g.weights.resize(static_cast<size_t>(m));
    in.read(reinterpret_cast<char*>(g.offsets.data()),
            static_cast<std::streamsize>((n + 1ull) * 8ull));
    in.read(reinterpret_cast<char*>(g.targets.data()),
            static_cast<std::streamsize>(m * 4ull));
    in.read(reinterpret_cast<char*>(g.weights.data()),
            static_cast<std::streamsize>(m * 8ull));
    if (!in) fail("truncated DCSR arrays");

    if (g.offsets[0] != 0 || g.offsets[n] != m) fail("invalid DCSR offsets");
    for (uint64_t i = 0; i < n; ++i) {
        if (g.offsets[i + 1] < g.offsets[i]) fail("non-monotonic DCSR offsets");
    }
    for (uint64_t e = 0; e < m; ++e) {
        if (g.targets[e] >= g.n) fail("DCSR target out of range");
        if (g.weights[e] < 0) fail("negative DCSR weight");
    }
    return g;
}

struct DijkstraContext {
    std::vector<W> dist;
    std::vector<uint32_t> stamp;
    uint32_t epoch = 0;
    std::vector<std::pair<W, uint32_t>> heap;

    explicit DijkstraContext(uint32_t n) : dist(n, 0), stamp(n, 0) {
        heap.reserve(1024);
    }

    void reset() {
        if (++epoch == 0) {
            std::fill(stamp.begin(), stamp.end(), 0);
            epoch = 1;
        }
        heap.clear();
    }

    void push(W d, uint32_t u) {
        heap.emplace_back(d, u);
        std::push_heap(heap.begin(), heap.end(),
                       [](const auto& a, const auto& b) { return a.first > b.first; });
    }

    std::pair<W, uint32_t> pop() {
        std::pop_heap(heap.begin(), heap.end(),
                      [](const auto& a, const auto& b) { return a.first > b.first; });
        auto top = heap.back();
        heap.pop_back();
        return top;
    }
};

struct QueryResult {
    W cost = INF;
    Stats stats;
};

QueryResult dijkstra_query(const CSR& g, uint32_t s, uint32_t t,
                           DijkstraContext& ctx) {
    ctx.reset();
    const uint32_t epoch = ctx.epoch;
    QueryResult out;
    ctx.stamp[s] = epoch;
    ctx.dist[s] = 0;
    ctx.push(0, s);

    while (!ctx.heap.empty()) {
        const auto [d, u] = ctx.pop();
        if (ctx.stamp[u] != epoch || ctx.dist[u] != d) continue;
        ++out.stats.popped;
        if (u == t) {
            out.cost = d;
            return out;
        }
        ++out.stats.settled;
        const uint64_t begin = g.offsets[u];
        const uint64_t end = g.offsets[u + 1];
        for (uint64_t ei = begin; ei < end; ++ei) {
            ++out.stats.relaxed;
            const uint32_t v = g.targets[static_cast<size_t>(ei)];
            const W nd = d + g.weights[static_cast<size_t>(ei)];
            if (ctx.stamp[v] != epoch || nd < ctx.dist[v]) {
                ctx.stamp[v] = epoch;
                ctx.dist[v] = nd;
                ctx.push(nd, v);
            }
        }
    }
    return out;
}

struct CHIndex {
    uint32_t n = 0;
    std::vector<uint32_t> fwd_offsets;
    std::vector<uint32_t> fwd_targets;
    std::vector<W> fwd_weights;
    std::vector<uint32_t> bwd_offsets;
    std::vector<uint32_t> bwd_targets;
    std::vector<W> bwd_weights;

    uint64_t index_bytes() const {
        return (fwd_offsets.size() + bwd_offsets.size()) * sizeof(uint32_t) +
               (fwd_targets.size() + bwd_targets.size()) * sizeof(uint32_t) +
               (fwd_weights.size() + bwd_weights.size()) * sizeof(W);
    }
    uint64_t upward_edges() const {
        return fwd_targets.size() + bwd_targets.size();
    }
};

struct CHBuildStats {
    uint64_t shortcuts_added = 0;
    uint64_t contractions = 0;
    uint64_t witness_searches = 0;
    uint64_t lazy_reinsertions = 0;
};

struct CHBuildResult {
    CHIndex index;
    CHBuildStats stats;
    double preprocessing_ms = 0.0;
};

struct ActiveGraph {
    uint32_t n;
    std::vector<std::vector<Edge>> out;
    std::vector<std::vector<Edge>> in;
    std::vector<uint8_t> contracted;

    explicit ActiveGraph(uint32_t node_count)
        : n(node_count), out(node_count), in(node_count), contracted(node_count, 0) {}
};

// Build active graph from CSR, dropping parallel arcs (keep cheapest per pair).
ActiveGraph build_active_graph(const CSR& g) {
    ActiveGraph ag(g.n);
    std::vector<Edge> tmp;
    for (uint32_t u = 0; u < g.n; ++u) {
        tmp.clear();
        for (uint64_t ei = g.offsets[u]; ei < g.offsets[u + 1]; ++ei) {
            tmp.push_back({g.targets[static_cast<size_t>(ei)],
                           g.weights[static_cast<size_t>(ei)]});
        }
        std::sort(tmp.begin(), tmp.end(), [](const Edge& a, const Edge& b) {
            if (a.to != b.to) return a.to < b.to;
            return a.w < b.w;
        });
        size_t write = 0;
        for (size_t i = 0; i < tmp.size(); ++i) {
            if (i > 0 && tmp[i].to == tmp[i - 1].to) continue;
            tmp[write++] = tmp[i];
        }
        ag.out[u].assign(tmp.begin(), tmp.begin() + static_cast<std::ptrdiff_t>(write));
    }
    for (uint32_t u = 0; u < g.n; ++u) {
        for (const Edge& e : ag.out[u]) {
            ag.in[e.to].push_back({u, e.w});
        }
    }
    return ag;
}

struct WitnessContext {
    std::vector<W> dist;
    std::vector<uint32_t> stamp;
    uint32_t epoch = 0;
    std::vector<std::pair<W, uint32_t>> heap;

    explicit WitnessContext(uint32_t n) : dist(n, 0), stamp(n, 0) {
        heap.reserve(256);
    }

    void reset() {
        if (++epoch == 0) {
            std::fill(stamp.begin(), stamp.end(), 0);
            epoch = 1;
        }
        heap.clear();
    }

    void push(W d, uint32_t u) {
        heap.emplace_back(d, u);
        std::push_heap(heap.begin(), heap.end(),
                       [](const auto& a, const auto& b) { return a.first > b.first; });
    }

    std::pair<W, uint32_t> pop() {
        std::pop_heap(heap.begin(), heap.end(),
                      [](const auto& a, const auto& b) { return a.first > b.first; });
        auto top = heap.back();
        heap.pop_back();
        return top;
    }
};

void witness_search(const ActiveGraph& ag, uint32_t src, uint32_t skip,
                    W max_limit, uint32_t settle_limit, WitnessContext& ctx) {
    ctx.reset();
    const uint32_t epoch = ctx.epoch;
    ctx.stamp[src] = epoch;
    ctx.dist[src] = 0;
    ctx.push(0, src);
    uint32_t settled = 0;
    while (!ctx.heap.empty()) {
        const auto [d, u] = ctx.pop();
        if (ctx.stamp[u] != epoch || ctx.dist[u] != d) continue;
        if (d > max_limit) break;
        ++settled;
        if (settled > settle_limit) break;
        for (const Edge& e : ag.out[u]) {
            if (e.to == skip || ag.contracted[e.to]) continue;
            const W nd = d + e.w;
            if (nd > max_limit) continue;
            if (ctx.stamp[e.to] != epoch || nd < ctx.dist[e.to]) {
                ctx.stamp[e.to] = epoch;
                ctx.dist[e.to] = nd;
                ctx.push(nd, e.to);
            }
        }
    }
}

struct NeighborList {
    std::vector<Edge> preds;
    std::vector<Edge> succs;
};

void gather_neighbors(const ActiveGraph& ag, uint32_t v, NeighborList& nl) {
    nl.preds.clear();
    nl.succs.clear();
    for (const Edge& e : ag.in[v]) {
        if (e.to == v || ag.contracted[e.to]) continue;
        nl.preds.push_back(e);
    }
    for (const Edge& e : ag.out[v]) {
        if (e.to == v || ag.contracted[e.to]) continue;
        nl.succs.push_back(e);
    }
    auto dedup = [](std::vector<Edge>& list) {
        std::sort(list.begin(), list.end(), [](const Edge& a, const Edge& b) {
            if (a.to != b.to) return a.to < b.to;
            return a.w < b.w;
        });
        size_t write = 0;
        for (size_t i = 0; i < list.size(); ++i) {
            if (i > 0 && list[i].to == list[i - 1].to) continue;
            list[write++] = list[i];
        }
        list.resize(write);
    };
    dedup(nl.preds);
    dedup(nl.succs);
}

struct ContractionConfig {
    uint32_t witness_settle_limit = 200;
};

// Returns edge difference: shortcuts_needed - (preds + succs).
// When add_shortcuts is true, actually inserts the shortcuts into ag.
int64_t process_contraction_candidate(ActiveGraph& ag, uint32_t v,
                                      NeighborList& nl, WitnessContext& wc,
                                      ContractionConfig cfg, bool add_shortcuts,
                                      CHBuildStats* stats) {
    gather_neighbors(ag, v, nl);
    if (nl.preds.empty() || nl.succs.empty()) {
        return -static_cast<int64_t>(nl.preds.size() + nl.succs.size());
    }
    W max_succ_w = 0;
    for (const Edge& s : nl.succs) max_succ_w = std::max(max_succ_w, s.w);

    int64_t shortcuts_needed = 0;
    for (const Edge& p : nl.preds) {
        const uint32_t u = p.to;
        const W w_uv = p.w;
        const W max_limit = w_uv + max_succ_w;
        witness_search(ag, u, v, max_limit, cfg.witness_settle_limit, wc);
        if (stats != nullptr) ++stats->witness_searches;
        const uint32_t epoch = wc.epoch;
        for (const Edge& s : nl.succs) {
            const uint32_t x = s.to;
            if (u == x) continue;
            const W cand = w_uv + s.w;
            const bool witness_exists =
                (wc.stamp[x] == epoch && wc.dist[x] <= cand);
            if (!witness_exists) {
                ++shortcuts_needed;
                if (add_shortcuts) {
                    ag.out[u].push_back({x, cand});
                    ag.in[x].push_back({u, cand});
                    if (stats != nullptr) ++stats->shortcuts_added;
                }
            }
        }
    }
    return shortcuts_needed -
           static_cast<int64_t>(nl.preds.size() + nl.succs.size());
}

CHBuildResult build_ch(const CSR& g, ContractionConfig cfg = {}) {
    const auto t0 = std::chrono::steady_clock::now();
    ActiveGraph ag = build_active_graph(g);
    WitnessContext wc(g.n);
    NeighborList nl;
    nl.preds.reserve(64);
    nl.succs.reserve(64);

    CHBuildResult result;
    result.index.n = g.n;
    std::vector<std::vector<Edge>> up_out(g.n), up_in(g.n);
    for (uint32_t u = 0; u < g.n; ++u) {
        up_out[u].reserve(ag.out[u].size());
        up_in[u].reserve(ag.in[u].size());
    }

    std::vector<int64_t> priority(g.n, 0);
    using PQItem = std::pair<int64_t, uint32_t>;
    std::priority_queue<PQItem, std::vector<PQItem>, std::greater<PQItem>> pq;
    for (uint32_t u = 0; u < g.n; ++u) {
        const int64_t in_deg = static_cast<int64_t>(ag.in[u].size());
        const int64_t out_deg = static_cast<int64_t>(ag.out[u].size());
        priority[u] = in_deg * out_deg - in_deg - out_deg;
        pq.emplace(priority[u], u);
    }

    auto clean_top = [&]() {
        while (!pq.empty()) {
            const auto [p, u] = pq.top();
            if (ag.contracted[u] || p != priority[u]) {
                pq.pop();
            } else {
                break;
            }
        }
    };

    uint64_t contracted_count = 0;
    while (contracted_count < g.n) {
        clean_top();
        if (pq.empty()) fail("CH priority queue emptied before all nodes contracted");
        const auto [p, v] = pq.top();
        (void)p;
        pq.pop();
        const int64_t exact =
            process_contraction_candidate(ag, v, nl, wc, cfg, false, nullptr);
        clean_top();
        const int64_t next_priority =
            pq.empty() ? std::numeric_limits<int64_t>::max() : pq.top().first;
        if (exact > next_priority) {
            priority[v] = exact;
            pq.emplace(exact, v);
            ++result.stats.lazy_reinsertions;
            continue;
        }

        // Contract v for real.
        process_contraction_candidate(ag, v, nl, wc, cfg, true, &result.stats);
        // Store upward edges incident to v (to still-active neighbours).
        gather_neighbors(ag, v, nl);
        up_out[v].assign(nl.succs.begin(), nl.succs.end());
        up_in[v].assign(nl.preds.begin(), nl.preds.end());
        ag.contracted[v] = 1;
        std::vector<Edge>().swap(ag.out[v]);
        std::vector<Edge>().swap(ag.in[v]);
        ++contracted_count;
        ++result.stats.contractions;
        priority[v] = exact;
    }

    auto flatten = [&](std::vector<std::vector<Edge>>& up,
                       std::vector<uint32_t>& offsets,
                       std::vector<uint32_t>& targets,
                       std::vector<W>& weights) {
        offsets.resize(static_cast<size_t>(g.n) + 1);
        uint64_t total = 0;
        for (uint32_t u = 0; u < g.n; ++u) {
            offsets[u] = static_cast<uint32_t>(total);
            total += up[u].size();
            if (total > std::numeric_limits<uint32_t>::max()) {
                fail("CH upward edge count exceeds uint32");
            }
        }
        offsets[g.n] = static_cast<uint32_t>(total);
        targets.resize(static_cast<size_t>(total));
        weights.resize(static_cast<size_t>(total));
        size_t cursor = 0;
        for (uint32_t u = 0; u < g.n; ++u) {
            for (const Edge& e : up[u]) {
                targets[cursor] = e.to;
                weights[cursor] = e.w;
                ++cursor;
            }
            std::vector<Edge>().swap(up[u]);
        }
    };
    flatten(up_out, result.index.fwd_offsets, result.index.fwd_targets,
            result.index.fwd_weights);
    flatten(up_in, result.index.bwd_offsets, result.index.bwd_targets,
            result.index.bwd_weights);

    const auto t1 = std::chrono::steady_clock::now();
    result.preprocessing_ms =
        std::chrono::duration<double, std::milli>(t1 - t0).count();
    return result;
}

struct CHSearchContext {
    std::vector<W> dist;
    std::vector<uint32_t> stamp;
    uint32_t epoch = 0;
    std::vector<std::pair<W, uint32_t>> heap;

    explicit CHSearchContext(uint32_t n) : dist(n, 0), stamp(n, 0) {}

    void reset() {
        if (++epoch == 0) {
            std::fill(stamp.begin(), stamp.end(), 0);
            epoch = 1;
        }
        heap.clear();
    }

    void push(W d, uint32_t u) {
        heap.emplace_back(d, u);
        std::push_heap(heap.begin(), heap.end(),
                       [](const auto& a, const auto& b) { return a.first > b.first; });
    }

    std::pair<W, uint32_t> pop() {
        std::pop_heap(heap.begin(), heap.end(),
                      [](const auto& a, const auto& b) { return a.first > b.first; });
        auto top = heap.back();
        heap.pop_back();
        return top;
    }
};

QueryResult ch_query(const CHIndex& idx, uint32_t s, uint32_t t,
                     CHSearchContext& fwd, CHSearchContext& bwd) {
    QueryResult out;
    if (s == t) {
        out.cost = 0;
        out.stats.popped = 1;
        out.stats.settled = 1;
        return out;
    }
    fwd.reset();
    bwd.reset();
    const uint32_t f_epoch = fwd.epoch;
    const uint32_t b_epoch = bwd.epoch;

    fwd.stamp[s] = f_epoch;
    fwd.dist[s] = 0;
    fwd.push(0, s);
    while (!fwd.heap.empty()) {
        const auto [d, u] = fwd.pop();
        if (fwd.stamp[u] != f_epoch || fwd.dist[u] != d) continue;
        ++out.stats.popped;
        ++out.stats.settled;
        for (uint32_t ei = idx.fwd_offsets[u]; ei < idx.fwd_offsets[u + 1]; ++ei) {
            ++out.stats.relaxed;
            const uint32_t v = idx.fwd_targets[ei];
            const W nd = d + idx.fwd_weights[ei];
            if (fwd.stamp[v] != f_epoch || nd < fwd.dist[v]) {
                fwd.stamp[v] = f_epoch;
                fwd.dist[v] = nd;
                fwd.push(nd, v);
            }
        }
    }

    W best = INF;
    bwd.stamp[t] = b_epoch;
    bwd.dist[t] = 0;
    bwd.push(0, t);
    while (!bwd.heap.empty()) {
        const auto [d, u] = bwd.pop();
        if (bwd.stamp[u] != b_epoch || bwd.dist[u] != d) continue;
        if (d >= best) break;
        ++out.stats.popped;
        ++out.stats.settled;
        if (fwd.stamp[u] == f_epoch) {
            const W cand = d + fwd.dist[u];
            if (cand < best) best = cand;
        }
        for (uint32_t ei = idx.bwd_offsets[u]; ei < idx.bwd_offsets[u + 1]; ++ei) {
            ++out.stats.relaxed;
            const uint32_t v = idx.bwd_targets[ei];
            const W nd = d + idx.bwd_weights[ei];
            if (nd >= best) continue;
            if (bwd.stamp[v] != b_epoch || nd < bwd.dist[v]) {
                bwd.stamp[v] = b_epoch;
                bwd.dist[v] = nd;
                bwd.push(nd, v);
                if (fwd.stamp[v] == f_epoch) {
                    const W cand = nd + fwd.dist[v];
                    if (cand < best) best = cand;
                }
            }
        }
    }
    out.cost = best;
    return out;
}

struct QueryInput {
    uint32_t source = 0;
    uint32_t target = 0;
    std::string tier;
    double euclid = 0.0;
};

std::vector<QueryInput> load_queries(const std::string& path) {
    std::ifstream in(path);
    if (!in) fail("cannot open queries file " + path);
    std::vector<QueryInput> queries;
    std::string line;
    bool first = true;
    while (std::getline(in, line)) {
        if (line.empty()) continue;
        if (first) {
            first = false;
            if (line.rfind("source", 0) == 0) continue;
        }
        std::istringstream ss(line);
        QueryInput q;
        if (!(ss >> q.source >> q.target >> q.tier >> q.euclid)) {
            fail("invalid query line: " + line);
        }
        queries.push_back(std::move(q));
    }
    return queries;
}

double peak_memory_mb() {
#ifdef _WIN32
    PROCESS_MEMORY_COUNTERS pmc{};
    if (GetProcessMemoryInfo(GetCurrentProcess(), &pmc, sizeof(pmc))) {
        return static_cast<double>(pmc.PeakWorkingSetSize) / (1024.0 * 1024.0);
    }
    return -1.0;
#else
    struct rusage ru {};
    if (getrusage(RUSAGE_SELF, &ru) == 0) {
        return static_cast<double>(ru.ru_maxrss) / 1024.0;
    }
    return -1.0;
#endif
}

std::string csv_escape(const std::string& s) {
    if (s.find_first_of(",\"\n") == std::string::npos) return s;
    std::string out = "\"";
    for (char c : s) {
        if (c == '"') out.push_back('"');
        out.push_back(c);
    }
    out.push_back('"');
    return out;
}

}  // namespace

int main(int argc, char** argv) {
    try {
        std::string graph_path;
        std::string queries_path;
        std::string out_queries_path;
        std::string out_meta_path;
        uint32_t warmup = 20;
        uint32_t repeats = 3;
        uint32_t settle_limit = 200;

        for (int i = 1; i < argc; ++i) {
            const std::string arg = argv[i];
            auto need = [&](const char* name) -> std::string {
                if (i + 1 >= argc) fail(std::string("missing value for ") + name);
                return argv[++i];
            };
            if (arg == "--graph") {
                graph_path = need("--graph");
            } else if (arg == "--queries") {
                queries_path = need("--queries");
            } else if (arg == "--out-queries") {
                out_queries_path = need("--out-queries");
            } else if (arg == "--out-meta") {
                out_meta_path = need("--out-meta");
            } else if (arg == "--warmup") {
                warmup = static_cast<uint32_t>(std::stoul(need("--warmup")));
            } else if (arg == "--repeats") {
                repeats = static_cast<uint32_t>(std::stoul(need("--repeats")));
            } else if (arg == "--witness-settle-limit") {
                settle_limit =
                    static_cast<uint32_t>(std::stoul(need("--witness-settle-limit")));
            } else {
                fail("unknown argument: " + arg);
            }
        }
        if (graph_path.empty() || queries_path.empty() ||
            out_queries_path.empty() || out_meta_path.empty()) {
            fail("required: --graph --queries --out-queries --out-meta");
        }
        if (repeats == 0) fail("--repeats must be >= 1");

        const auto t_load0 = std::chrono::steady_clock::now();
        CSR graph = load_dcsr(graph_path);
        const auto t_load1 = std::chrono::steady_clock::now();
        const double load_ms =
            std::chrono::duration<double, std::milli>(t_load1 - t_load0).count();

        ContractionConfig cfg;
        cfg.witness_settle_limit = settle_limit;
        CHBuildResult ch = build_ch(graph, cfg);

        const std::vector<QueryInput> queries = load_queries(queries_path);
        if (queries.empty()) fail("no queries loaded");
        for (const QueryInput& q : queries) {
            if (q.source >= graph.n || q.target >= graph.n) {
                fail("query endpoint out of range");
            }
        }

        std::ofstream out_csv(out_queries_path, std::ios::binary);
        if (!out_csv) fail("cannot open " + out_queries_path);
        out_csv << "repeat,algorithm,source_csr,target_csr,source_dimacs,target_dimacs,"
                   "tier,status,cost,nodes_popped,nodes_settled,edges_relaxed,"
                   "elapsed_ms,mismatch_vs_dijkstra\n";
        out_csv << std::fixed << std::setprecision(6);

        DijkstraContext dctx(graph.n);
        CHSearchContext fctx(graph.n), bctx(graph.n);
        std::vector<W> dijkstra_costs(queries.size(), INF);
        std::vector<W> first_repeat_dijkstra(queries.size(), INF);
        uint64_t mismatches = 0;

        for (uint32_t rep = 0; rep < repeats; ++rep) {
            const size_t warm = std::min<size_t>(warmup, queries.size());
            for (size_t i = 0; i < warm; ++i) {
                (void)dijkstra_query(graph, queries[i].source, queries[i].target, dctx);
            }
            for (size_t i = 0; i < queries.size(); ++i) {
                const QueryInput& q = queries[i];
                const auto t0 = std::chrono::steady_clock::now();
                const QueryResult r =
                    dijkstra_query(graph, q.source, q.target, dctx);
                const auto t1 = std::chrono::steady_clock::now();
                const double ms =
                    std::chrono::duration<double, std::milli>(t1 - t0).count();
                dijkstra_costs[i] = r.cost;
                if (rep == 0) first_repeat_dijkstra[i] = r.cost;
                if (rep > 0 && r.cost != first_repeat_dijkstra[i]) {
                    fail("Dijkstra baseline cost changed between repeats");
                }
                out_csv << rep << ",dijkstra," << q.source << ',' << q.target
                        << ',' << (q.source + 1) << ',' << (q.target + 1) << ','
                        << csv_escape(q.tier) << ','
                        << (r.cost >= INF ? "unreachable" : "ok") << ','
                        << (r.cost >= INF ? "inf" : std::to_string(r.cost)) << ','
                        << r.stats.popped << ',' << r.stats.settled << ','
                        << r.stats.relaxed << ',' << ms << ",0\n";
            }

            for (size_t i = 0; i < warm; ++i) {
                (void)ch_query(ch.index, queries[i].source, queries[i].target, fctx,
                               bctx);
            }
            for (size_t i = 0; i < queries.size(); ++i) {
                const QueryInput& q = queries[i];
                const auto t0 = std::chrono::steady_clock::now();
                const QueryResult r =
                    ch_query(ch.index, q.source, q.target, fctx, bctx);
                const auto t1 = std::chrono::steady_clock::now();
                const double ms =
                    std::chrono::duration<double, std::milli>(t1 - t0).count();
                const bool mismatch = r.cost != dijkstra_costs[i];
                if (mismatch) ++mismatches;
                out_csv << rep << ",ch," << q.source << ',' << q.target << ','
                        << (q.source + 1) << ',' << (q.target + 1) << ','
                        << csv_escape(q.tier) << ','
                        << (r.cost >= INF ? "unreachable" : "ok") << ','
                        << (r.cost >= INF ? "inf" : std::to_string(r.cost)) << ','
                        << r.stats.popped << ',' << r.stats.settled << ','
                        << r.stats.relaxed << ',' << ms << ','
                        << (mismatch ? 1 : 0) << '\n';
            }
        }
        out_csv.close();
        if (!out_csv) fail("failed while writing " + out_queries_path);

        const double peak_mb = peak_memory_mb();
        const uint64_t csr_bytes =
            (graph.offsets.size()) * sizeof(uint64_t) +
            (graph.targets.size()) * sizeof(uint32_t) +
            (graph.weights.size()) * sizeof(W);
        std::ofstream meta(out_meta_path, std::ios::binary);
        if (!meta) fail("cannot open " + out_meta_path);
        meta << "{\n"
             << "  \"nodes\": " << graph.n << ",\n"
             << "  \"edges\": " << graph.m << ",\n"
             << "  \"queries\": " << queries.size() << ",\n"
             << "  \"warmup\": " << warmup << ",\n"
             << "  \"repeats\": " << repeats << ",\n"
             << "  \"witness_settle_limit\": " << settle_limit << ",\n"
             << "  \"load_ms\": " << std::fixed << std::setprecision(3) << load_ms
             << ",\n"
             << "  \"ch_preprocess_ms\": " << ch.preprocessing_ms << ",\n"
             << "  \"ch_upward_edges\": " << ch.index.upward_edges() << ",\n"
             << "  \"ch_shortcuts_added\": " << ch.stats.shortcuts_added << ",\n"
             << "  \"ch_witness_searches\": " << ch.stats.witness_searches << ",\n"
             << "  \"ch_lazy_reinsertions\": " << ch.stats.lazy_reinsertions << ",\n"
             << "  \"peak_memory_mb\": " << peak_mb << ",\n"
             << "  \"index_bytes\": " << ch.index.index_bytes() << ",\n"
             << "  \"csr_bytes\": " << csr_bytes << ",\n"
             << "  \"mismatches_vs_dijkstra\": " << mismatches << "\n"
             << "}\n";
        meta.close();
        if (!meta) fail("failed while writing " + out_meta_path);

        std::cout << "N2_NATIVE_OK nodes=" << graph.n << " edges=" << graph.m
                  << " queries=" << queries.size()
                  << " load_ms=" << std::fixed << std::setprecision(3) << load_ms
                  << " ch_preprocess_ms=" << ch.preprocessing_ms
                  << " upward_edges=" << ch.index.upward_edges()
                  << " shortcuts=" << ch.stats.shortcuts_added
                  << " index_bytes=" << ch.index.index_bytes()
                  << " peak_memory_mb=" << peak_mb
                  << " mismatches=" << mismatches << '\n';
        return mismatches == 0 ? 0 : 2;
    } catch (const std::exception& error) {
        std::cerr << "ERROR: " << error.what() << '\n';
        return 1;
    }
}
