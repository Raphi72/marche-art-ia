import json
import re

with open('art_market_data_v1.json', 'r', encoding='utf-8') as f:
    v1 = json.load(f)
with open('art_market_data_v2.json', 'r', encoding='utf-8') as f:
    v2 = json.load(f)

# Optional: Add id to each
for i, item in enumerate(v1):
    item['id'] = f"v1-{i}"
for i, item in enumerate(v2):
    item['id'] = f"v2-{i}"

data = v1 + v2
js_payload = f"window.ART_MARKET_DATA = {json.dumps(data)};\n"

with open('index.html', 'r', encoding='utf-8') as f:
    html = f.read()

# 1. Inject JSON Data
if "window.ART_MARKET_DATA" not in html:
    html = html.replace('<script type="text/babel">', f'<script>\n{js_payload}</script>\n    <script type="text/babel">')

# 2. Inject useArtData Hook
hook_code = """
        // --- Data Hook ---
        const useArtData = () => {
            return React.useMemo(() => {
                const rawData = window.ART_MARKET_DATA || [];
                const artworks = rawData.map((item, index) => {
                    const price = item.price_realized || item.price_estimate || 'N/A';
                    let priceValue = parseFloat(price.replace(/[^0-9.]/g, '')) || 0;
                    if (price.includes('HKD')) priceValue = priceValue / 7.8;
                    const growthVal = item.ai_analysis ? item.ai_analysis.performance_score - 50 : (Math.random() * 20 - 10);
                    const tag = item.ai_analysis ? item.ai_analysis.trend : (priceValue > 50000 ? 'Premium' : 'Emerging');
                    
                    // Normalize the local image path to ensure it loads in browser correctly (replace backslashes)
                    let imgPath = item.local_image_path ? item.local_image_path.replace(/\\\\/g, '/') : item.image_url;
                    
                    return {
                        id: item.id || `art-${index}`,
                        title: item.title,
                        artist: item.artist || 'Unknown',
                        price: price,
                        priceValue: priceValue,
                        growth: `${growthVal > 0 ? '+' : ''}${growthVal.toFixed(1)}%`,
                        isNegative: growthVal < 0,
                        color: growthVal < 0 ? 'text-red-500' : 'text-emerald-500',
                        img: imgPath,
                        source: item.source,
                        tag: tag,
                        date: item.sale_date,
                        ai_analysis: item.ai_analysis,
                        chart: 'M0,80 L50,90 L100,70 L150,75 L200,40 L250,55 L300,' + (30 - growthVal)
                    };
                });
                
                const artistMap = {};
                artworks.forEach(art => {
                    const aName = art.artist;
                    if (!artistMap[aName]) {
                        artistMap[aName] = {
                            id: encodeURIComponent(aName),
                            name: aName,
                            title: art.source === 'christies' ? 'Chinese Painting' : 'Contemporary',
                            loc: art.source === 'christies' ? 'Hong Kong' : 'USA',
                            img: art.img, // preview image
                            marketCap: 'N/A',
                            growth: art.growth,
                            works: []
                        };
                    }
                    artistMap[aName].works.push(art);
                });
                const artists = Object.values(artistMap);
                return { artworks, artists };
            }, []);
        };
"""

if "const useArtData" not in html:
    html = html.replace('// --- Pages ---', hook_code + '\n        // --- Pages ---')

# We can replace the contents of DashboardPage to use the dynamic data for the featured spotlight
# Replace the Featured Spotlight in DashboardPage to use real data
dashboard_spotlight = """
                    {/* Featured Spotlight */}
                    <FadeIn delay={0.2} className="grid grid-cols-1 lg:grid-cols-2 gap-0 mb-24 rounded-xl overflow-hidden shadow-2xl border border-primary/20 cursor-pointer group" onClick={() => navigate('/artwork/' + topArt.id)}>
                        <div className="relative h-[400px] lg:h-auto overflow-hidden bg-slate-100 dark:bg-slate-900">
                            <img alt="Featured Masterpiece" className="w-full h-full object-cover group-hover:scale-105 transition-transform duration-700" src={topArt.img} />
                            <div className="absolute inset-0 bg-gradient-to-t from-charcoal/90 to-transparent flex flex-col justify-end p-8 md:p-12 text-white">
                                <span className="bg-primary px-3 py-1 text-[10px] font-bold uppercase tracking-widest w-fit mb-4 rounded-sm">{topArt.tag}</span>
                                <h3 className="text-3xl md:text-4xl font-extrabold mb-2 italic line-clamp-2">{topArt.title}</h3>
                                <p className="text-sm opacity-80 uppercase tracking-widest">{topArt.artist}</p>
                            </div>
                        </div>
                        <div className="bg-charcoal text-white p-8 md:p-12 lg:p-20 flex flex-col justify-center gap-8 relative overflow-hidden">
                            <div className="absolute top-0 right-0 p-8 opacity-5">
                                <span className="material-symbols-outlined text-9xl text-primary">diamond</span>
                            </div>
                            <div className="relative z-10">
                                <h3 className="text-xs font-bold uppercase tracking-[0.5em] text-primary mb-4">Top Performer</h3>
                                <h2 className="text-3xl md:text-4xl font-light leading-tight text-white">Acquire a prized piece of <span className="font-bold text-primary">Art History.</span></h2>
                                <div className="space-y-6 border-y border-white/10 py-8 my-8">
                                    <div className="flex justify-between">
                                        <span className="text-sm opacity-60">Price Realized</span>
                                        <span className="font-bold text-emerald-400">{topArt.price}</span>
                                    </div>
                                    <div className="flex justify-between">
                                        <span className="text-sm opacity-60">Source</span>
                                        <span className="font-bold text-white capitalize">{topArt.source}</span>
                                    </div>
                                    <div className="flex justify-between">
                                        <span className="text-sm opacity-60">Growth Indicator</span>
                                        <span className={`font-bold ${topArt.color}`}>{topArt.growth}</span>
                                    </div>
                                </div>
                                <button onClick={(e) => { e.stopPropagation(); navigate('/artwork/' + topArt.id); }} className="w-full sm:w-auto bg-primary text-white px-8 py-4 rounded-sm font-extrabold uppercase tracking-widest text-sm hover:bg-primary-dark transition-colors">View Details</button>
                            </div>
                        </div>
                    </FadeIn>
"""

# Let's inject useArtData into DashboardPage
if "const { artworks } = useArtData();" not in html:
    html = html.replace('const DashboardPage = () => {\n            const navigate = useNavigate();', 
                        'const DashboardPage = () => {\n            const navigate = useNavigate();\n            const { artworks } = useArtData();\n            const topArt = artworks[0];')

# We need to replace the old featured spotlight
pattern_spotlight = re.compile(r'\{\/\* Featured Spotlight \*\/\}.*?(?=<\/motion\.div>)', re.DOTALL)
html = pattern_spotlight.sub(dashboard_spotlight.strip(), html)

# Replace DiscoveryPage
discovery_replacement = """
        const DiscoveryPage = () => {
            const navigate = useNavigate();
            const { artworks } = useArtData();
            const featuredWorks = artworks.slice(0, 12);
            
            return (
                <motion.div
                    initial={{ opacity: 0, y: 20 }}
                    animate={{ opacity: 1, y: 0 }}
                    exit={{ opacity: 0, y: -15 }}
                    transition={{ duration: 0.45, ease: "easeInOut" }}
                    className="flex-1 flex flex-col lg:flex-row px-6 lg:px-20 py-8 gap-8 marble-bg w-full max-w-[1600px] mx-auto"
                >
                    <aside className="w-full lg:w-72 flex flex-col gap-8 shrink-0">
                        <section className="bg-white dark:bg-slate-900 p-6 rounded-xl border border-primary/10 shadow-sm marble-texture">
                            <h3 className="text-primary font-bold text-lg mb-6 flex items-center gap-2">
                                <span className="material-symbols-outlined">filter_list</span> Filters
                            </h3>
                            <div className="space-y-6">
                                <div>
                                    <p className="text-xs uppercase tracking-widest text-slate-500 dark:text-slate-400 font-bold mb-3">Sort By</p>
                                    <div className="flex flex-col gap-2">
                                        {['Recent Sales', 'Top Performers', 'Most Viewed'].map((era, i) => (
                                            <label key={i} className="flex items-center gap-3 cursor-pointer group">
                                                <input defaultChecked={i === 0} className="form-radio text-primary bg-transparent border-primary/40 focus:ring-primary/20" name="era" type="radio" />
                                                <span className="text-sm text-slate-600 dark:text-slate-300 group-hover:text-primary transition-colors">{era}</span>
                                            </label>
                                        ))}
                                    </div>
                                </div>
                            </div>
                        </section>
                    </aside>
                    <div className="flex-1 flex flex-col gap-10">
                        <section>
                            <div className="flex items-center justify-between mb-6">
                                <h2 className="text-2xl font-bold text-charcoal dark:text-white tracking-tight">Market Collection Data</h2>
                            </div>
                            <motion.div
                                variants={{hidden: {}, show: { transition: { staggerChildren: 0.1, delayChildren: 0.1 } }}}
                                initial="hidden"
                                animate="show"
                                className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-6"
                            >
                                {artworks.map((item, i) => (
                                    <motion.div variants={{hidden: { opacity: 0, y: 30, scale: 0.97 }, show: { opacity: 1, y: 0, scale: 1, transition: { duration: 0.55, ease: [0.25, 0.46, 0.45, 0.94] } }}} whileHover={{ y: -5 }} whileTap={{ scale: 0.98 }} key={i} className="bg-white dark:bg-slate-900 rounded-xl overflow-hidden border border-primary/10 flex flex-col group hover:border-primary/40 hover:shadow-xl transition-all cursor-pointer" onClick={() => navigate('/artwork/' + item.id)}>
                                        <div className="relative aspect-square overflow-hidden bg-slate-100 dark:bg-slate-800">
                                            <img className="w-full h-full object-cover transition-transform duration-700 group-hover:scale-110" src={item.img} />
                                            <div className="absolute top-4 right-4 bg-white/90 dark:bg-charcoal/90 backdrop-blur-md px-3 py-1 rounded-sm text-[10px] font-bold text-primary border border-primary/20 uppercase tracking-widest">{item.tag}</div>
                                        </div>
                                        <div className="p-6 flex flex-col flex-1">
                                            <div className="flex justify-between items-start mb-2">
                                                <div className="overflow-hidden">
                                                    <h4 className="text-charcoal dark:text-white font-bold text-md leading-tight group-hover:text-primary transition-colors truncate" title={item.title}>{item.title}</h4>
                                                    <p className="text-slate-500 text-sm italic truncate">{item.artist}</p>
                                                </div>
                                            </div>
                                            <div className="mt-auto pt-6 border-t border-slate-100 dark:border-slate-800 flex items-end justify-between">
                                                <div>
                                                    <p className="text-[10px] uppercase font-bold text-slate-400 mb-1">Value</p>
                                                    <p className="text-primary font-bold">{item.price}</p>
                                                </div>
                                                <div className="flex flex-col items-end">
                                                    <span className={`text-[10px] font-bold ${item.color}`}>{item.growth}</span>
                                                </div>
                                            </div>
                                        </div>
                                    </motion.div>
                                ))}
                            </motion.div>
                        </section>
                    </div>
                </motion.div>
            );
        };
"""

# Replace ArtistsPage
artists_replacement = """
        const ArtistsPage = () => {
            const navigate = useNavigate();
            const { artists } = useArtData();

            return (
                <motion.div
                    initial={{ opacity: 0, y: 20 }}
                    animate={{ opacity: 1, y: 0 }}
                    exit={{ opacity: 0, y: -15 }}
                    transition={{ duration: 0.45, ease: "easeInOut" }}
                    className="max-w-7xl mx-auto w-full px-6 md:px-10 py-12 marble-bg"
                >
                    <FadeIn className="flex flex-col md:flex-row justify-between items-start md:items-end mb-12 gap-6">
                        <div>
                            <div className="inline-flex items-center gap-2 px-3 py-1 rounded-sm bg-primary/10 text-primary text-xs font-bold uppercase tracking-widest mb-4">
                                Curated Directory
                            </div>
                            <h1 className="text-4xl md:text-5xl font-black text-charcoal dark:text-white">Featured Artists</h1>
                            <p className="text-slate-500 mt-4 max-w-xl">Discover our curated selection of verified artists available for fractional investment.</p>
                        </div>
                    </FadeIn>

                    <motion.div
                        variants={{hidden: {}, show: { transition: { staggerChildren: 0.1, delayChildren: 0.1 } }}}
                        initial="hidden"
                        animate="show"
                        className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-8"
                    >
                        {artists.map((artist, index) => (
                            <motion.div variants={{hidden: { opacity: 0, y: 30, scale: 0.97 }, show: { opacity: 1, y: 0, scale: 1, transition: { duration: 0.55, ease: [0.25, 0.46, 0.45, 0.94] } }}} key={index} whileHover={{ y: -6 }} whileTap={{ scale: 0.98 }}>
                                <div className="h-full bg-white dark:bg-slate-900 border border-primary/10 rounded-xl overflow-hidden group hover:border-primary/40 hover:shadow-2xl hover:shadow-primary/5 transition-all cursor-pointer flex flex-col" onClick={() => navigate(`/artist/${artist.id}`)}>
                                    <div className="aspect-[4/3] overflow-hidden relative">
                                        <div className="absolute inset-0 bg-cover bg-center transition-transform duration-700 group-hover:scale-110" style={{ backgroundImage: `url('${artist.img}')` }}></div>
                                        <div className="absolute inset-0 bg-gradient-to-t from-charcoal/90 via-charcoal/20 to-transparent opacity-60 group-hover:opacity-80 transition-opacity"></div>
                                        <div className="absolute bottom-4 left-4">
                                            <p className="text-primary text-[10px] font-bold uppercase tracking-widest bg-white/90 dark:bg-charcoal/90 px-2 py-0.5 rounded-sm backdrop-blur-md inline-block">{artist.works.length} Works</p>
                                        </div>
                                    </div>
                                    <div className="p-6 flex flex-col flex-1">
                                        <div className="flex justify-between items-start mb-4">
                                            <div>
                                                <h3 className="text-xl font-bold text-charcoal dark:text-white group-hover:text-primary transition-colors">{artist.name}</h3>
                                            </div>
                                        </div>
                                        <div className="mt-auto pt-4 border-t border-slate-100 dark:border-slate-800 flex justify-between items-center">
                                            <button className="text-primary text-xs font-bold uppercase tracking-widest group-hover:text-primary transition-colors flex items-center gap-1">
                                                View Profile <span className="material-symbols-outlined text-[14px]">arrow_forward</span>
                                            </button>
                                        </div>
                                    </div>
                                </div>
                            </motion.div>
                        ))}
                    </motion.div>
                </motion.div>
            );
        };
"""

# Replace ArtistProfilePage
profile_replacement = """
        const ArtistProfilePage = () => {
            const { id } = useParams();
            const { artists } = useArtData();
            const navigate = useNavigate();
            
            const artist = artists.find(a => a.id === id) || artists[0];

            return (
                <motion.div
                    initial={{ opacity: 0, y: 20 }}
                    animate={{ opacity: 1, y: 0 }}
                    exit={{ opacity: 0, y: -15 }}
                    transition={{ duration: 0.45, ease: "easeInOut" }}
                    key={id}
                    className="max-w-7xl mx-auto w-full px-6 md:px-10 py-10 marble-bg"
                >
                    <FadeIn className="flex flex-col lg:flex-row gap-12 items-center mb-16">
                        <motion.div
                            initial={{ opacity: 0, scale: 0.9, rotate: -3 }}
                            animate={{ opacity: 1, scale: 1, rotate: 0 }}
                            transition={{ duration: 0.7, ease: "easeOut" }}
                            className="relative group shrink-0"
                        >
                            <div className="absolute -inset-4 bg-primary/10 rounded-xl blur-xl group-hover:bg-primary/20 transition duration-500"></div>
                            <div className="relative size-64 md:size-80 rounded-sm overflow-hidden border-4 border-white dark:border-slate-800 shadow-2xl">
                                <div className="w-full h-full bg-cover bg-center group-hover:scale-105 transition-transform duration-700" style={{ backgroundImage: `url("${artist.img}")` }}></div>
                            </div>
                        </motion.div>
                        <motion.div
                            variants={{hidden: {}, show: { transition: { staggerChildren: 0.1, delayChildren: 0.1 } }}}
                            initial="hidden"
                            animate="show"
                            className="flex-1 text-center lg:text-left"
                        >
                            <motion.h1 variants={{hidden: { opacity: 0, y: 30, scale: 0.97 }, show: { opacity: 1, y: 0, scale: 1, transition: { duration: 0.55, ease: [0.25, 0.46, 0.45, 0.94] } }}} className="text-5xl md:text-6xl font-black text-charcoal dark:text-white mb-4">{artist.name}</motion.h1>
                            <motion.div variants={{hidden: { opacity: 0, y: 30, scale: 0.97 }, show: { opacity: 1, y: 0, scale: 1, transition: { duration: 0.55, ease: [0.25, 0.46, 0.45, 0.94] } }}} className="flex flex-wrap justify-center lg:justify-start gap-4 mt-8">
                                <motion.button whileHover={{ scale: 1.04, y: -2 }} whileTap={{ scale: 0.96 }} onClick={() => navigate(-1)} className="bg-primary hover:bg-primary-dark text-white font-bold py-3 px-10 rounded-sm transition-all shadow-lg uppercase text-sm tracking-widest">Back</motion.button>
                            </motion.div>
                        </motion.div>
                    </FadeIn>

                    <FadeIn delay={0.2} className="space-y-12 mb-16">
                        <section>
                            <h3 className="text-2xl font-bold text-charcoal dark:text-white mb-8 border-b-2 border-primary/20 pb-2 inline-block">Artworks</h3>
                            <div className="grid md:grid-cols-3 xl:grid-cols-4 gap-6">
                                {artist.works.map((work, i) => (
                                    <div key={i} className="group cursor-pointer" onClick={() => navigate('/artwork/' + work.id)}>
                                        <div className="aspect-[4/5] rounded-sm overflow-hidden mb-3 border border-primary/10 bg-slate-100 dark:bg-slate-800">
                                            <div className="w-full h-full bg-cover bg-center group-hover:scale-110 transition-transform duration-700" style={{ backgroundImage: `url('${work.img}')` }}></div>
                                        </div>
                                        <p className="font-bold text-charcoal dark:text-white truncate">{work.title}</p>
                                        <p className="text-sm text-primary font-bold">{work.price}</p>
                                    </div>
                                ))}
                            </div>
                        </section>
                    </FadeIn>
                </motion.div>
            );
        };
"""

# Replace ArtworkDashboardPage
artwork_replacement = """
        const ArtworkDashboardPage = () => {
            const { id } = useParams();
            const { artworks } = useArtData();
            const navigate = useNavigate();

            const data = artworks.find(a => a.id === id) || artworks[0];
            const trendBg = data.isNegative ? 'bg-red-500/10' : 'bg-emerald-500/10';
            const trendText = data.isNegative ? 'text-red-500' : 'text-emerald-500';

            return (
                <motion.div
                    initial={{ opacity: 0, y: 20 }}
                    animate={{ opacity: 1, y: 0 }}
                    exit={{ opacity: 0, y: -15 }}
                    transition={{ duration: 0.45, ease: "easeInOut" }}
                    key={id}
                    className="max-w-7xl mx-auto w-full px-6 md:px-10 py-10 marble-bg"
                >
                    <FadeIn className="mb-8">
                        <motion.button whileHover={{ x: -4 }} whileTap={{ scale: 0.97 }} transition={{ type: "spring", stiffness: 400 }} onClick={() => navigate(-1)} className="flex items-center gap-2 text-slate-500 hover:text-primary transition-colors text-sm font-bold uppercase tracking-widest">
                            <span className="material-symbols-outlined text-[16px]">arrow_back</span>
                            Back to Collection
                        </motion.button>
                    </FadeIn>

                    <div className="grid lg:grid-cols-2 gap-12 lg:gap-20">
                        <FadeIn direction="left" className="flex flex-col gap-6">
                            <motion.div
                                whileHover={{ scale: 1.01 }}
                                transition={{ type: "spring", stiffness: 200 }}
                                className="w-full aspect-[4/5] rounded-xl overflow-hidden shadow-2xl border border-primary/10 relative group bg-slate-100 dark:bg-slate-900"
                            >
                                <img src={data.img} alt={data.title} className="w-full h-full object-contain transition-transform duration-700 group-hover:scale-105" />
                                <div className="absolute inset-0 bg-black/40 opacity-0 group-hover:opacity-100 transition-opacity flex items-center justify-center backdrop-blur-sm cursor-zoom-in">
                                    <motion.span initial={{ scale: 0 }} whileInView={{ scale: 1 }} className="material-symbols-outlined text-white text-5xl">zoom_in</motion.span>
                                </div>
                            </motion.div>
                        </FadeIn>

                        <FadeIn direction="right" className="flex flex-col gap-8">
                            <div className="flex flex-col border-b border-primary/10 pb-8">
                                <div className="flex justify-between items-start mb-4">
                                    <div className="inline-flex items-center gap-2 px-3 py-1 rounded-sm bg-primary/10 text-primary text-[10px] font-bold uppercase tracking-widest">
                                        Active Market: {data.source}
                                    </div>
                                </div>

                                <h1 className="text-4xl md:text-5xl font-black text-charcoal dark:text-white mb-2">{data.title}</h1>
                                <p className="text-xl text-slate-500 italic mb-8 cursor-pointer hover:text-primary transition-colors" onClick={() => navigate('/artist/' + encodeURIComponent(data.artist))}>{data.artist}</p>

                                <div className="flex items-end justify-between">
                                    <div>
                                        <p className="text-xs font-bold uppercase tracking-widest text-slate-400 mb-1">Valuation</p>
                                        <h2 className="text-4xl font-extrabold text-charcoal dark:text-white">{data.price}</h2>
                                    </div>
                                    <div className={`px-4 py-2 rounded-sm flex items-center gap-2 ${trendBg}`}>
                                        <span className={`material-symbols-outlined ${trendText}`}>{data.isNegative ? 'trending_down' : 'trending_up'}</span>
                                        <span className={`font-bold text-lg ${trendText}`}>{data.growth}</span>
                                    </div>
                                </div>
                            </div>

                            {data.ai_analysis && (
                                <div className="bg-white dark:bg-slate-900 p-6 rounded-xl shadow-sm border border-primary/10">
                                    <h3 className="font-bold text-primary uppercase tracking-widest text-xs mb-2">AI Analysis</h3>
                                    <p className="text-charcoal dark:text-white">{data.ai_analysis.comment}</p>
                                    <p className="text-sm text-slate-500 mt-2">Score: {data.ai_analysis.performance_score}</p>
                                </div>
                            )}
                            
                            <div className="bg-white dark:bg-slate-900 p-6 rounded-xl shadow-sm border border-primary/10">
                                <h3 className="font-bold text-charcoal dark:text-white uppercase tracking-widest text-xs mb-6">Price History</h3>
                                <div className="h-48 w-full flex items-end relative py-4">
                                    <svg className="w-full h-full overflow-visible" viewBox="0 0 300 120" preserveAspectRatio="none">
                                        <line x1="0" y1="30" x2="300" y2="30" stroke="currentColor" strokeWidth="1" className="text-slate-200 dark:text-slate-800" strokeDasharray="4 4" />
                                        <line x1="0" y1="75" x2="300" y2="75" stroke="currentColor" strokeWidth="1" className="text-slate-200 dark:text-slate-800" strokeDasharray="4 4" />
                                        <line x1="0" y1="120" x2="300" y2="120" stroke="currentColor" strokeWidth="1" className="text-slate-200 dark:text-slate-800" strokeDasharray="4 4" />
                                        <motion.path d={data.chart} fill="none" stroke={data.color === 'text-red-500' ? '#ef4444' : '#10b981'} strokeWidth="3" vectorEffect="non-scaling-stroke" initial={{ pathLength: 0, opacity: 0 }} animate={{ pathLength: 1, opacity: 1 }} transition={{ duration: 1.6, ease: "easeInOut", delay: 0.3 }}></motion.path>
                                    </svg>
                                </div>
                            </div>
                        </FadeIn>
                    </div>
                </motion.div>
            );
        };
"""

html = re.sub(r'const DiscoveryPage = \(\) => \{.*?(?=const ArtistsPage = \(\) => \{)', discovery_replacement, html, flags=re.DOTALL)
html = re.sub(r'const ArtistsPage = \(\) => \{.*?(?=const ArtistProfilePage = \(\) => \{)', artists_replacement, html, flags=re.DOTALL)
html = re.sub(r'const ArtistProfilePage = \(\) => \{.*?(?=const ArtworkDashboardPage = \(\) => \{)', profile_replacement, html, flags=re.DOTALL)
html = re.sub(r'const ArtworkDashboardPage = \(\) => \{.*?(?=\/\/ --- Main App Component ---)', artwork_replacement, html, flags=re.DOTALL)

with open('index.html', 'w', encoding='utf-8') as f:
    f.write(html)
print("Updated index.html successfully")
