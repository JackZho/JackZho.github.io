"""Original vector illustration for the local dashboard. Coordinates are illustrative."""
def city():
    art=['''<svg aria-hidden="true" viewBox="0 0 620 208" width="620" height="208">
    <defs>
      <linearGradient id="fade"><stop stop-color="white" stop-opacity="0"/><stop offset=".25" stop-color="white"/></linearGradient>
      <mask id="shade"><rect width="100%" height="100%" fill="url(#fade)"/></mask>
      <pattern id="roads" patternUnits="userSpaceOnUse" width="100" height="50"><path d="M0 0L100 50M100 0L0 50" stroke="#599695" opacity=".2" fill="none" stroke-width=".8"/></pattern>
    </defs><g mask="url(#shade)">
    <rect width="620" height="208" fill="url(#roads)"/>
    <g fill="none" stroke-linejoin="round">
    <path d="M-50 160L180 45 460 185 700 65M178 230L399 119 608 14M310 -10L700 185M-10 28L430 248" stroke="#447276" stroke-width="19" opacity=".54"/>
    <path d="M-50 160L180 45 460 185 700 65M178 230L399 119 608 14M310 -10L700 185M-10 28L430 248" stroke="#8db2af" stroke-width=".9" stroke-dasharray="6 6"/>
    </g>''']
    def shape(pts,fill,stroke='none',width=.75):
        art.append('<polygon points="'+' '.join(f'{x},{y}' for x,y in pts)+f'" fill="{fill}" stroke="{stroke}" stroke-width="{width}"/>')
    def block(x,y,a,b,h,colors=('#36616b','#224857','#193747','#528087')):
        root=[(x,y),(x-a,y-a/2),(x-a+b,y-(a+b)/2),(x+b,y-b/2)]
        top=[(i,j-h) for i,j in root]
        for k,(i,j) in enumerate([(0,1),(3,0)]):
            shape([root[i],root[j],top[j],top[i]],colors[k+1],colors[3])
        shape(top,colors[0],colors[3])
    def pin(x,y):
        art.append(f'<g transform="translate({x},{y})"><ellipse rx="14" ry="7" fill="#ffb05a" opacity=".25"/><ellipse rx="9" ry="4" fill="none" stroke="#ffd8a0"/><path fill="#ffb05a" d="M0 0C-32 -32 0 -42 10 -28Q17 -19 0 0"/><circle cy="-21" r="5" fill="#123747"/></g>')
    for x,y,a,b,h in [(64,55,51,47,38),(120,79,42,33,58),(230,48,47,33,30),(304,24,36,58,36),(420,84,60,60,31),(510,35,61,33,18),(607,101,46,55,65),(555,85,33,34,43),(110,208,67,50,47),(209,210,44,36,21),(460,240,57,57,29),(610,220,75,39,52)]:
        block(x,y,a,b,h)
        block(x,y-h-4,a*.54,b*.6,4)
        for j in range(7,h-2,8):
            for k in range(6,int(a)-4,10):
                shape([(x-k,y-j-k/2),(x-k-6,y-j-k/2-3),(x-k-6,y-j-3-k/2-3),(x-k,y-j-3-k/2)],'#699b9b' if (j+k)%3==1 else '#3d6a72')
    block(199,146,60,89,27,('#679092','#315663','#244454','#80a5a0'))
    for k in range(0,77,12):
        block(196+k,138-k/2,47,4,20,('#94b9b2','#3c6d75','#436872','none'))
    for k in [8,35,62]:
        block(199+k,146-k/2,2,18,19,('#efb871','#e4a857','#d68542','none'))
    art.append('<path d="M108 192L199 146l89 44 138-69 53 27 82-41" stroke="#ffc279" stroke-width="2.8" fill="none" stroke-linejoin="round" stroke-dasharray="5 4"/>')
    pin(204,102)
    pin(561,107)
    # Cargo van in the foreground, heading towards the second stop.
    art.append('''<g transform="translate(377,152)">
    <path d="M-60 5L12 31 73 1 4 -30z" fill="#082331" opacity=".65"/>
    <path d="M-58 -35L-13 -58 22 -41 -24 -18z" fill="#ffcf84"/>
    <path d="M-58 -35L-24 -18V16L-58 -1z" fill="#c26d31"/><path d="M-24 -18L22 -41V-7L-24 16z" fill="#f59641"/>
    <path d="M-51 -27L-30 -16V7L-51 -4zM-40 -21V1" fill="none" stroke="#ffb46d"/>
    <path d="M-16 -11L12 -25M-16 -6L4 -16" stroke="#fcda9e" stroke-width="2"/>
    <path d="M22 -30L-9 -46 10 -55 41 -40z" fill="#f6fff9"/><path d="M22 -30L41 -40 49 -29 57 -25V-14L22 4z" fill="#c3dfdd"/>
    <path d="M41 -40L10 -55 19 -43 49 -29z" fill="#749eaa"/>
    <path d="M26 -28L40 -35 45 -28 26 -18z" fill="#21434e"/>
    <path d="M-23 15L57 -25V-15L-23 25z" fill="#87aaa8"/>
    <path d="M-58 -2L-23 15V25L-58 7z" fill="#507380"/>
    <path d="M-55 -2v5m27 8v5" stroke="#ff9357" stroke-width="4"/>''')
    for k in [-10,41]:
        art.append(f'<g transform="translate({k},{15-(k+10)/2}) skewY(-25)"><ellipse rx="8" ry="10" fill="#0b2334"/><ellipse rx="4" ry="5" fill="#b2c4c6"/></g>')
    art.append('</g></g></svg>')
    return ''.join(art)

