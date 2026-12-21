// Original Yuki vector cels. Run from repository root with node art/draw.js <frames-dir>.
const fs=require('fs'),dir=process.argv[2]
for (let bye of [false,true]) for(let i=0;i<44;i++){
const t=i/44*Math.PI*2,s=Math.sin(t),c=Math.cos(t),hop=Math.abs(Math.sin(t*2)),navy='#202045',skin='#ffdfd4',snow='#fafaff',ice='#c3ccf4',gold='#ffb640'
let a='<svg xmlns="http://www.w3.org/2000/svg" width="1024" height="512" viewBox="0 0 512 256"><g stroke="'+navy+'" stroke-width="3" stroke-linecap="round" stroke-linejoin="round">'
function group(tr){a+='<g transform="'+tr+'">'}
function end(){a+='</g>'}
function path(d,f='none',w=3,k=navy){a+='<path d="'+d+'" fill="'+f+'" stroke-width="'+w+'" stroke="'+k+'"/>'}
function oval(x,y,r,h,f,w=0){a+='<ellipse cx="'+x+'" cy="'+y+'" rx="'+r+'" ry="'+h+'" fill="'+f+'" stroke-width="'+w+'"/>'}
function rect(x,y,w,h,f){a+='<rect x="'+x+'" y="'+y+'" width="'+w+'" height="'+h+'" fill="'+f+'" stroke="none"/>'}
function star(x,y,r,f){group('translate('+x+' '+y+') scale('+r+')');path('M0 -1 Q.12 -.12 .8 0 Q.12 .12 0 1 Q-.12 .12 -.8 0 Q-.12 -.12 0 -1',f,0);end()}
rect(0,0,512,256,bye?'#51458b':'#3555c4')
oval(264,178,225,187,bye?'#a578af':'#7199ff')
oval(269,205,195,173,bye?'#ffa893':'#9feaff')
oval(392,70,28,28,'#fff5c5')
for(let j=0;j<17;j++){
let h=(j*37)%78+40,x=j*32
rect(x,227-h,31,h,bye?'#56468a':'#4569d1')
for(let m=0;m<4;m++)rect(x+6+(m%2)*12,235-h+Math.floor(m/2)*16,6,8,m%3?gold:ice)
}
rect(0,214,512,42,navy)
for(let x of [0,468]){rect(x,0,44,256,navy);rect(x+6,0,29,256,'#514f87');rect(x+9,0,4,256,ice)}
for(let j=0;j<9;j++)star(62+(j*79)%385,12+(41*j)%188,6+5*Math.sin(t*2+j),'#fff8bb')
// Hoodie and head
let nod=bye?Math.pow(Math.max(0,-c),2):0
group('translate(251 '+(125+4*s-(!bye?hop*5:0))+')')
path('M-105 152 Q-91 84 -55 80 L61 77 Q101 102 108 148Z','#333565')
path('M-84 83 Q-108 119 -16 137 L1 103 Q28 146 98 106 L72 76Z','#535996')
path('M-54 92 L-8 129 L48 91',gold,6,gold)
path('M-42 124 L-49 155 M42 124 L48 152',snow,4,ice)
group('translate(0 '+(nod*14)+') rotate('+(bye?5+3*s:-5+3*s)+')')
path('M-104 22 Q-128 -97 -31 -111 Q57 -135 98 -64 Q117 -32 104 38 Q106 62 125 57 Q120 75 101 76 L110 84 Q76 102 37 90 L-80 95 L-74 86 Q-113 98 -126 67 Q-109 75 -103 44Z',ice)
path('M-91 -22 Q-108 76 -15 96 Q3 102 27 93 Q105 71 91 -23 L38 -74 L-61 -57Z',skin)
path('M-85 10 L-54 -8 L-64 15 L-24 -9 L-32 12 L15 -19 L40 3 L42 -7 L78 21 L72 -41 L-71 -52Z','#efb7b9',0)
for(let sign of [-1,1]){
group('scale('+sign+' 1)')
oval(65,54,18,7,'#ff9b9c')
path('M55 54 l3 -5 M62 55 l3 -5 M69 55 l3 -5','none',1.5,'#dd6172')
path(bye?'M28 -11 Q47 0 64 -4':'M28 -6 Q43 -17 61 -12','none',3,'#706689')
let closed=(i>=28&&i<=30)||(!bye&&sign===1&&i>=9&&i<=16)
if(closed)path(bye?'M22 29 Q47 49 66 26 l8 -4':'M22 32 Q45 6 67 31 l7 -4','none',6)
else {
oval(44,27,23,25,'#fffdfc')
oval(42,27,18,25,'#2857ce',2)
oval(42,38,15,12,'#43dfff')
oval(42,22,11,17,'#182667')
oval(36,14,6,6,'white');oval(52,34,3,3,'white')
star(42,40,7,'white')
path('M20 21 Q25 -1 65 3 L76 -2 L68 8 L77 8 L66 17 Q47 -3 20 21Z',navy)
if(bye)oval(60,47,7,3,'#8cdfff')
}
end()
}
if(bye)path('M-10 68 Q0 '+(74+5*s)+' 11 68','none',3,'#9b4758')
else {path('M-17 61 Q-3 66 17 60 Q12 '+(99+5*s)+' -7 79 Q-14 76 -17 61Z','#b04b65');oval(1,75,8,4,'#ff9493')}
// Hair locks
path('M-103 39 Q-135 -79 -54 -112 Q-22 -126 3 -117 Q-14 -130 -37 -126 Q-4 -151 20 -117 Q111 -106 110 -17 L103 45 Q80 -10 43 -42 L55 -10 Q19 -26 6 -61 Q7 -18 -37 5 L-23 -37 Q-50 -3 -73 3 L-62 -27 Q-87 -5 -103 39Z',snow)
for(let k of [-1,1]){
group('scale('+k+' 1)')
path('M88 -32 Q76 48 62 77 L83 61 Q81 87 58 95 Q99 99 106 64 Q116 19 98 -23',snow)
path('M99 -9 Q103 68 77 86 Q118 68 99 -9',ice,0)
path('M22 -101 Q63 -98 83 -48 M72 -54 L80 -33 M-1 -95 Q-3 -56 -17 -41','none',2,ice)
end()
}
path('M-105 -23 l27 -12 l6 8 l-29 13Z M-101 -7 l23 -11 l4 7 l-25 12Z','#4982f5',2)
star(91,-33,15,gold)
end()
// Articulated wave
group('translate(108 130) rotate('+(bye?18+13*Math.sin(t*2):24+19*Math.sin(t*3))+')')
path('M-23 -52 Q-39 -89 -32 -94 Q-28 -99 -18 -81 L-21 -111 Q-17 -121 -10 -112 L-5 -91 L-3 -122 Q4 -132 9 -119 L10 -95 L16 -114 Q23 -120 26 -109 L22 -84 Q34 -102 39 -92 Q40 -77 22 -51Z',skin)
path('M-17 -78 Q2 -80 3 -65','none',2,'#dd8786')
path('M-34 -58 L32 -58 L39 -23 Q52 26 5 40 L-42 36Z','#444782')
path('M-35 -59 H33 V-35 H-35Z','#6168ac')
for(let x=-25;x<32;x+=12)path('M'+x+' -56 v17','none',2,'#363465')
end()
end()
// Chicken
group('translate(101 '+(213-hop*(bye?6:30))+') rotate('+s*8+')')
path('M-16 23 v12 h8 M8 23 v12 h8','none',6,'#ef9537')
path('M-12 -20 Q-26 -48 -9 -41 Q-3 -60 5 -39 Q28 -46 9 -18Z','#ff595a')
path('M-39 0 Q-26 -40 2 -32 Q27 -31 31 -2 Q51 37 0 33 Q-33 35 -39 15 L-54 -7Z','#fff7e1')
oval(17,-11,4,6,navy);path('M29 -10 l17 6 l-16 7Z',gold)
path('M-11 4 Q-36 '+(-10-18*hop)+' -30 9 Q-29 21 -10 19','#fff7e1')
end()
let slide=bye?Math.max(0,(i-31)/12):Math.max(0,1-i/9)
slide=slide*slide*(3-2*slide)
for(let sign of [-1,1]){
group(sign===1?'translate(512 0) scale(-1 1)':'translate(0 0)')
let edge=slide*254
rect(edge-256,0,258,256,'#393864');rect(edge-20,0,17,256,navy);rect(edge-14,0,4,256,gold)
path('M'+(edge-186)+' 0 l-70 160 v50 l94 -210Z','#4c5088',0)
end()
}
if(slide>.88)star(256,125,19,gold)
a+='</g></svg>'
fs.writeFileSync(dir+'/'+(bye?'farewell':'welcome')+String(i).padStart(2,'0')+'.svg',a)
}
