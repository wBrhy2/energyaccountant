(function(){var o=globalThis,h=o.ShadowRoot&&(o.ShadyCSS===void 0||o.ShadyCSS.nativeShadow)&&`adoptedStyleSheets`in Document.prototype&&`replace`in CSSStyleSheet.prototype,g=Symbol(),te=new WeakMap,i=class{constructor(e,t,n){if(this._$cssResult$=!0,n!==g)throw Error("CSSResult is not constructable. Use `unsafeCSS` or `css` instead.");this.cssText=e,this.t=t}get styleSheet(){let e=this.o,t=this.t;if(h&&e===void 0){let n=t!==void 0&&t.length===1;n&&(e=te.get(t)),e===void 0&&((this.o=e=new CSSStyleSheet).replaceSync(this.cssText),n&&te.set(t,e))}return e}toString(){return this.cssText}},a=e=>new i(typeof e==`string`?e:e+``,void 0,g),e=(e,...t)=>new i(e.length===1?e[0]:t.reduce((t,n,r)=>t+(e=>{if(!0===e._$cssResult$)return e.cssText;if(typeof e==`number`)return e;throw Error(`Value passed to 'css' function must be a 'css' function result: `+e+`. Use 'unsafeCSS' to pass non-literal values, but take care to ensure page security.`)})(n)+e[r+1],e[0]),e,g),s=(e,t)=>{if(h)e.adoptedStyleSheets=t.map(e=>e instanceof CSSStyleSheet?e:e.styleSheet);else for(let n of t){let t=document.createElement(`style`),r=o.litNonce;r!==void 0&&t.setAttribute(`nonce`,r),t.textContent=n.cssText,e.appendChild(t)}},c=h?e=>e:e=>e instanceof CSSStyleSheet?(e=>{let t=``;for(let n of e.cssRules)t+=n.cssText;return a(t)})(e):e,{is:l,defineProperty:u,getOwnPropertyDescriptor:d,getOwnPropertyNames:f,getOwnPropertySymbols:p,getPrototypeOf:m}=Object,t=globalThis,n=t.trustedTypes,ee=n?n.emptyScript:``,r=t.reactiveElementPolyfillSupport,_=(e,t)=>e,v={toAttribute(e,t){switch(t){case Boolean:e=e?ee:null;break;case Object:case Array:e=e==null?e:JSON.stringify(e)}return e},fromAttribute(e,t){let n=e;switch(t){case Boolean:n=e!==null;break;case Number:n=e===null?null:Number(e);break;case Object:case Array:try{n=JSON.parse(e)}catch{n=null}}return n}},ne=(e,t)=>!l(e,t),re={attribute:!0,type:String,converter:v,reflect:!1,useDefault:!1,hasChanged:ne};Symbol.metadata??=Symbol(`metadata`),t.litPropertyMetadata??=new WeakMap;var y=class extends HTMLElement{static addInitializer(e){this._$Ei(),(this.l??=[]).push(e)}static get observedAttributes(){return this.finalize(),this._$Eh&&[...this._$Eh.keys()]}static createProperty(e,t=re){if(t.state&&(t.attribute=!1),this._$Ei(),this.prototype.hasOwnProperty(e)&&((t=Object.create(t)).wrapped=!0),this.elementProperties.set(e,t),!t.noAccessor){let n=Symbol(),r=this.getPropertyDescriptor(e,n,t);r!==void 0&&u(this.prototype,e,r)}}static getPropertyDescriptor(e,t,n){let{get:r,set:i}=d(this.prototype,e)??{get(){return this[t]},set(e){this[t]=e}};return{get:r,set(t){let a=r?.call(this);i?.call(this,t),this.requestUpdate(e,a,n)},configurable:!0,enumerable:!0}}static getPropertyOptions(e){return this.elementProperties.get(e)??re}static _$Ei(){if(this.hasOwnProperty(_(`elementProperties`)))return;let e=m(this);e.finalize(),e.l!==void 0&&(this.l=[...e.l]),this.elementProperties=new Map(e.elementProperties)}static finalize(){if(this.hasOwnProperty(_(`finalized`)))return;if(this.finalized=!0,this._$Ei(),this.hasOwnProperty(_(`properties`))){let e=this.properties,t=[...f(e),...p(e)];for(let n of t)this.createProperty(n,e[n])}let e=this[Symbol.metadata];if(e!==null){let t=litPropertyMetadata.get(e);if(t!==void 0)for(let[e,n]of t)this.elementProperties.set(e,n)}this._$Eh=new Map;for(let[e,t]of this.elementProperties){let n=this._$Eu(e,t);n!==void 0&&this._$Eh.set(n,e)}this.elementStyles=this.finalizeStyles(this.styles)}static finalizeStyles(e){let t=[];if(Array.isArray(e)){let n=new Set(e.flat(1/0).reverse());for(let e of n)t.unshift(c(e))}else e!==void 0&&t.push(c(e));return t}static _$Eu(e,t){let n=t.attribute;return!1===n?void 0:typeof n==`string`?n:typeof e==`string`?e.toLowerCase():void 0}constructor(){super(),this._$Ep=void 0,this.isUpdatePending=!1,this.hasUpdated=!1,this._$Em=null,this._$Ev()}_$Ev(){this._$ES=new Promise(e=>this.enableUpdating=e),this._$AL=new Map,this._$E_(),this.requestUpdate(),this.constructor.l?.forEach(e=>e(this))}addController(e){(this._$EO??=new Set).add(e),this.renderRoot!==void 0&&this.isConnected&&e.hostConnected?.()}removeController(e){this._$EO?.delete(e)}_$E_(){let e=new Map,t=this.constructor.elementProperties;for(let n of t.keys())this.hasOwnProperty(n)&&(e.set(n,this[n]),delete this[n]);e.size>0&&(this._$Ep=e)}createRenderRoot(){let e=this.shadowRoot??this.attachShadow(this.constructor.shadowRootOptions);return s(e,this.constructor.elementStyles),e}connectedCallback(){this.renderRoot??=this.createRenderRoot(),this.enableUpdating(!0),this._$EO?.forEach(e=>e.hostConnected?.())}enableUpdating(e){}disconnectedCallback(){this._$EO?.forEach(e=>e.hostDisconnected?.())}attributeChangedCallback(e,t,n){this._$AK(e,n)}_$ET(e,t){let n=this.constructor.elementProperties.get(e),r=this.constructor._$Eu(e,n);if(r!==void 0&&!0===n.reflect){let i=(n.converter?.toAttribute===void 0?v:n.converter).toAttribute(t,n.type);this._$Em=e,i==null?this.removeAttribute(r):this.setAttribute(r,i),this._$Em=null}}_$AK(e,t){let n=this.constructor,r=n._$Eh.get(e);if(r!==void 0&&this._$Em!==r){let e=n.getPropertyOptions(r),i=typeof e.converter==`function`?{fromAttribute:e.converter}:e.converter?.fromAttribute===void 0?v:e.converter;this._$Em=r;let a=i.fromAttribute(t,e.type);this[r]=a??this._$Ej?.get(r)??a,this._$Em=null}}requestUpdate(e,t,n,r=!1,i){if(e!==void 0){let a=this.constructor;if(!1===r&&(i=this[e]),n??=a.getPropertyOptions(e),!((n.hasChanged??ne)(i,t)||n.useDefault&&n.reflect&&i===this._$Ej?.get(e)&&!this.hasAttribute(a._$Eu(e,n))))return;this.C(e,t,n)}!1===this.isUpdatePending&&(this._$ES=this._$EP())}C(e,t,{useDefault:n,reflect:r,wrapped:i},a){n&&!(this._$Ej??=new Map).has(e)&&(this._$Ej.set(e,a??t??this[e]),!0!==i||a!==void 0)||(this._$AL.has(e)||(this.hasUpdated||n||(t=void 0),this._$AL.set(e,t)),!0===r&&this._$Em!==e&&(this._$Eq??=new Set).add(e))}async _$EP(){this.isUpdatePending=!0;try{await this._$ES}catch(e){Promise.reject(e)}let e=this.scheduleUpdate();return e!=null&&await e,!this.isUpdatePending}scheduleUpdate(){return this.performUpdate()}performUpdate(){if(!this.isUpdatePending)return;if(!this.hasUpdated){if(this.renderRoot??=this.createRenderRoot(),this._$Ep){for(let[e,t]of this._$Ep)this[e]=t;this._$Ep=void 0}let e=this.constructor.elementProperties;if(e.size>0)for(let[t,n]of e){let{wrapped:e}=n,r=this[t];!0!==e||this._$AL.has(t)||r===void 0||this.C(t,void 0,n,r)}}let e=!1,t=this._$AL;try{(e=this.shouldUpdate(t))?(this.willUpdate(t),this._$EO?.forEach(e=>e.hostUpdate?.()),this.update(t)):this._$EM()}catch(t){throw e=!1,this._$EM(),t}e&&this._$AE(t)}willUpdate(e){}_$AE(e){this._$EO?.forEach(e=>e.hostUpdated?.()),this.hasUpdated||(this.hasUpdated=!0,this.firstUpdated(e)),this.updated(e)}_$EM(){this._$AL=new Map,this.isUpdatePending=!1}get updateComplete(){return this.getUpdateComplete()}getUpdateComplete(){return this._$ES}shouldUpdate(e){return!0}update(e){this._$Eq&&=this._$Eq.forEach(e=>this._$ET(e,this[e])),this._$EM()}updated(e){}firstUpdated(e){}};y.elementStyles=[],y.shadowRootOptions={mode:`open`},y[_(`elementProperties`)]=new Map,y[_(`finalized`)]=new Map,r?.({ReactiveElement:y}),(t.reactiveElementVersions??=[]).push(`2.1.2`);var ie=globalThis,ae=e=>e,b=ie.trustedTypes,oe=b?b.createPolicy(`lit-html`,{createHTML:e=>e}):void 0,se=`$lit$`,x=`lit$${Math.random().toFixed(9).slice(2)}$`,ce=`?`+x,le=`<${ce}>`,S=document,C=()=>S.createComment(``),w=e=>e===null||typeof e!=`object`&&typeof e!=`function`,ue=Array.isArray,de=e=>ue(e)||typeof e?.[Symbol.iterator]==`function`,et=`[ 	
\f\r]`,T=/<(?:(!--|\/[^a-zA-Z])|(\/?[a-zA-Z][^>\s]*)|(\/?$))/g,tt=/-->/g,nt=/>/g,E=RegExp(`>|${et}(?:([^\\s"'>=/]+)(${et}*=${et}*(?:[^ 	
\f\r"'\`<>=]|("|')|))|$)`,`g`),rt=/'/g,it=/"/g,at=/^(?:script|style|textarea|title)$/i,D=(e=>(t,...n)=>({_$litType$:e,strings:t,values:n}))(1),O=Symbol.for(`lit-noChange`),k=Symbol.for(`lit-nothing`),ot=new WeakMap,A=S.createTreeWalker(S,129);function st(e,t){if(!ue(e)||!e.hasOwnProperty(`raw`))throw Error(`invalid template strings array`);return oe===void 0?t:oe.createHTML(t)}var ct=(e,t)=>{let n=e.length-1,r=[],i,a=t===2?`<svg>`:t===3?`<math>`:``,o=T;for(let t=0;t<n;t++){let n=e[t],s,c,l=-1,u=0;for(;u<n.length&&(o.lastIndex=u,(c=o.exec(n))!==null);)u=o.lastIndex,o===T?c[1]===`!--`?o=tt:c[1]===void 0?c[2]===void 0?c[3]!==void 0&&(o=E):(at.test(c[2])&&(i=RegExp(`</`+c[2],`g`)),o=E):o=nt:o===E?c[0]===`>`?(o=i??T,l=-1):c[1]===void 0?l=-2:(l=o.lastIndex-c[2].length,s=c[1],o=c[3]===void 0?E:c[3]===`"`?it:rt):o===it||o===rt?o=E:o===tt||o===nt?o=T:(o=E,i=void 0);let d=o===E&&e[t+1].startsWith(`/>`)?` `:``;a+=o===T?n+le:l>=0?(r.push(s),n.slice(0,l)+se+n.slice(l)+x+d):n+x+(l===-2?t:d)}return[st(e,a+(e[n]||`<?>`)+(t===2?`</svg>`:t===3?`</math>`:``)),r]},lt=class e{constructor({strings:t,_$litType$:n},r){let i;this.parts=[];let a=0,o=0,s=t.length-1,c=this.parts,[l,u]=ct(t,n);if(this.el=e.createElement(l,r),A.currentNode=this.el.content,n===2||n===3){let e=this.el.content.firstChild;e.replaceWith(...e.childNodes)}for(;(i=A.nextNode())!==null&&c.length<s;){if(i.nodeType===1){if(i.hasAttributes())for(let e of i.getAttributeNames())if(e.endsWith(se)){let t=u[o++],n=i.getAttribute(e).split(x),r=/([.?@])?(.*)/.exec(t);c.push({type:1,index:a,name:r[2],strings:n,ctor:r[1]===`.`?dt:r[1]===`?`?en:r[1]===`@`?tn:N}),i.removeAttribute(e)}else e.startsWith(x)&&(c.push({type:6,index:a}),i.removeAttribute(e));if(at.test(i.tagName)){let e=i.textContent.split(x),t=e.length-1;if(t>0){i.textContent=b?b.emptyScript:``;for(let n=0;n<t;n++)i.append(e[n],C()),A.nextNode(),c.push({type:2,index:++a});i.append(e[t],C())}}}else if(i.nodeType===8){if(i.data===ce)c.push({type:2,index:a});else{let e=-1;for(;(e=i.data.indexOf(x,e+1))!==-1;)c.push({type:7,index:a}),e+=x.length-1}}a++}}static createElement(e,t){let n=S.createElement(`template`);return n.innerHTML=e,n}};function j(e,t,n=e,r){if(t===O)return t;let i=r===void 0?n._$Cl:n._$Co?.[r],a=w(t)?void 0:t._$litDirective$;return i?.constructor!==a&&(i?._$AO?.(!1),a===void 0?i=void 0:(i=new a(e))._$AT(e,n,r),r===void 0?n._$Cl=i:(n._$Co??=[])[r]=i),i!==void 0&&(t=j(e,i._$AS(e,t.values),i,r)),t}var ut=class{constructor(e,t){this._$AV=[],this._$AN=void 0,this._$AD=e,this._$AM=t}get parentNode(){return this._$AM.parentNode}get _$AU(){return this._$AM._$AU}u(e){let{el:{content:t},parts:n}=this._$AD,r=(e?.creationScope??S).importNode(t,!0);A.currentNode=r;let i=A.nextNode(),a=0,o=0,s=n[0];for(;s!==void 0;){if(a===s.index){let t;s.type===2?t=new M(i,i.nextSibling,this,e):s.type===1?t=new s.ctor(i,s.name,s.strings,this,e):s.type===6&&(t=new nn(i,this,e)),this._$AV.push(t),s=n[++o]}a!==s?.index&&(i=A.nextNode(),a++)}return A.currentNode=S,r}p(e){let t=0;for(let n of this._$AV)n!==void 0&&(n.strings===void 0?n._$AI(e[t]):(n._$AI(e,n,t),t+=n.strings.length-2)),t++}},M=class e{get _$AU(){return this._$AM?._$AU??this._$Cv}constructor(e,t,n,r){this.type=2,this._$AH=k,this._$AN=void 0,this._$AA=e,this._$AB=t,this._$AM=n,this.options=r,this._$Cv=r?.isConnected??!0}get parentNode(){let e=this._$AA.parentNode,t=this._$AM;return t!==void 0&&e?.nodeType===11&&(e=t.parentNode),e}get startNode(){return this._$AA}get endNode(){return this._$AB}_$AI(e,t=this){e=j(this,e,t),w(e)?e===k||e==null||e===``?(this._$AH!==k&&this._$AR(),this._$AH=k):e!==this._$AH&&e!==O&&this._(e):e._$litType$===void 0?e.nodeType===void 0?de(e)?this.k(e):this._(e):this.T(e):this.$(e)}O(e){return this._$AA.parentNode.insertBefore(e,this._$AB)}T(e){this._$AH!==e&&(this._$AR(),this._$AH=this.O(e))}_(e){this._$AH!==k&&w(this._$AH)?this._$AA.nextSibling.data=e:this.T(S.createTextNode(e)),this._$AH=e}$(e){let{values:t,_$litType$:n}=e,r=typeof n==`number`?this._$AC(e):(n.el===void 0&&(n.el=lt.createElement(st(n.h,n.h[0]),this.options)),n);if(this._$AH?._$AD===r)this._$AH.p(t);else{let e=new ut(r,this),n=e.u(this.options);e.p(t),this.T(n),this._$AH=e}}_$AC(e){let t=ot.get(e.strings);return t===void 0&&ot.set(e.strings,t=new lt(e)),t}k(t){ue(this._$AH)||(this._$AH=[],this._$AR());let n=this._$AH,r,i=0;for(let a of t)i===n.length?n.push(r=new e(this.O(C()),this.O(C()),this,this.options)):r=n[i],r._$AI(a),i++;i<n.length&&(this._$AR(r&&r._$AB.nextSibling,i),n.length=i)}_$AR(e=this._$AA.nextSibling,t){for(this._$AP?.(!1,!0,t);e!==this._$AB;){let t=ae(e).nextSibling;ae(e).remove(),e=t}}setConnected(e){this._$AM===void 0&&(this._$Cv=e,this._$AP?.(e))}},N=class{get tagName(){return this.element.tagName}get _$AU(){return this._$AM._$AU}constructor(e,t,n,r,i){this.type=1,this._$AH=k,this._$AN=void 0,this.element=e,this.name=t,this._$AM=r,this.options=i,n.length>2||n[0]!==``||n[1]!==``?(this._$AH=Array(n.length-1).fill(new String),this.strings=n):this._$AH=k}_$AI(e,t=this,n,r){let i=this.strings,a=!1;if(i===void 0)e=j(this,e,t,0),(a=!w(e)||e!==this._$AH&&e!==O)&&(this._$AH=e);else{let r=e,o,s;for(e=i[0],o=0;o<i.length-1;o++)(s=j(this,r[n+o],t,o))===O&&(s=this._$AH[o]),a||=!w(s)||s!==this._$AH[o],s===k?e=k:e!==k&&(e+=(s??``)+i[o+1]),this._$AH[o]=s}a&&!r&&this.j(e)}j(e){e===k?this.element.removeAttribute(this.name):this.element.setAttribute(this.name,e??``)}},dt=class extends N{constructor(){super(...arguments),this.type=3}j(e){this.element[this.name]=e===k?void 0:e}},en=class extends N{constructor(){super(...arguments),this.type=4}j(e){this.element.toggleAttribute(this.name,!!e&&e!==k)}},tn=class extends N{constructor(e,t,n,r,i){super(e,t,n,r,i),this.type=5}_$AI(e,t=this){if((e=j(this,e,t,0)??k)===O)return;let n=this._$AH,r=e===k&&n!==k||e.capture!==n.capture||e.once!==n.once||e.passive!==n.passive,i=e!==k&&(n===k||r);r&&this.element.removeEventListener(this.name,this,n),i&&this.element.addEventListener(this.name,this,e),this._$AH=e}handleEvent(e){typeof this._$AH==`function`?this._$AH.call(this.options?.host??this.element,e):this._$AH.handleEvent(e)}},nn=class{constructor(e,t,n){this.element=e,this.type=6,this._$AN=void 0,this._$AM=t,this.options=n}get _$AU(){return this._$AM._$AU}_$AI(e){j(this,e)}},rn={M:se,P:x,A:ce,C:1,L:ct,R:ut,D:de,V:j,I:M,H:N,N:en,U:tn,B:dt,F:nn};(0,ie.litHtmlPolyfillSupport)?.(lt,M),(ie.litHtmlVersions??=[]).push(`3.3.3`);var an=(e,t,n)=>{let r=n?.renderBefore??t,i=r._$litPart$;if(i===void 0){let e=n?.renderBefore??null;r._$litPart$=i=new M(t.insertBefore(C(),e),e,void 0,n??{})}return i._$AI(e),i},on=globalThis,P=class extends y{constructor(){super(...arguments),this.renderOptions={host:this},this._$Do=void 0}createRenderRoot(){let e=super.createRenderRoot();return this.renderOptions.renderBefore??=e.firstChild,e}update(e){let t=this.render();this.hasUpdated||(this.renderOptions.isConnected=this.isConnected),super.update(e),this._$Do=an(t,this.renderRoot,this.renderOptions)}connectedCallback(){super.connectedCallback(),this._$Do?.setConnected(!0)}disconnectedCallback(){super.disconnectedCallback(),this._$Do?.setConnected(!1)}render(){return O}};P._$litElement$=!0,P.finalized=!0,on.litElementHydrateSupport?.({LitElement:P}),(0,on.litElementPolyfillSupport)?.({LitElement:P}),(on.litElementVersions??=[]).push(`4.2.2`);var sn=e=>(t,n)=>{n===void 0?customElements.define(e,t):n.addInitializer(()=>{customElements.define(e,t)})},cn={attribute:!0,type:String,converter:v,reflect:!1,hasChanged:ne},ln=(e=cn,t,n)=>{let{kind:r,metadata:i}=n,a=globalThis.litPropertyMetadata.get(i);if(a===void 0&&globalThis.litPropertyMetadata.set(i,a=new Map),r===`setter`&&((e=Object.create(e)).wrapped=!0),a.set(n.name,e),r===`accessor`){let{name:r}=n;return{set(n){let i=t.get.call(this);t.set.call(this,n),this.requestUpdate(r,i,e,!0,n)},init(t){return t!==void 0&&this.C(r,void 0,e,t),t}}}if(r===`setter`){let{name:r}=n;return function(n){let i=this[r];t.call(this,n),this.requestUpdate(r,i,e,!0,n)}}throw Error(`Unsupported decorator location: `+r)};function un(e){return(t,n)=>typeof n==`object`?ln(e,t,n):((e,t,n)=>{let r=t.hasOwnProperty(n);return t.constructor.createProperty(n,e),r?Object.getOwnPropertyDescriptor(t,n):void 0})(e,t,n)}function F(e){return un({...e,state:!0,attribute:!1})}var dn={ATTRIBUTE:1,CHILD:2,PROPERTY:3,BOOLEAN_ATTRIBUTE:4,EVENT:5,ELEMENT:6},er=e=>(...t)=>({_$litDirective$:e,values:t}),tr=class{constructor(e){}get _$AU(){return this._$AM._$AU}_$AT(e,t,n){this._$Ct=e,this._$AM=t,this._$Ci=n}_$AS(e,t){return this.update(e,t)}update(e,t){return this.render(...t)}},{I:nr}=rn,rr=e=>e,ir=()=>document.createComment(``),I=(e,t,n)=>{let r=e._$AA.parentNode,i=t===void 0?e._$AB:t._$AA;if(n===void 0)n=new nr(r.insertBefore(ir(),i),r.insertBefore(ir(),i),e,e.options);else{let t=n._$AB.nextSibling,a=n._$AM,o=a!==e;if(o){let t;n._$AQ?.(e),n._$AM=e,n._$AP!==void 0&&(t=e._$AU)!==a._$AU&&n._$AP(t)}if(t!==i||o){let e=n._$AA;for(;e!==t;){let t=rr(e).nextSibling;rr(r).insertBefore(e,i),e=t}}}return n},L=(e,t,n=e)=>(e._$AI(t,n),e),ar={},or=(e,t=ar)=>e._$AH=t,sr=e=>e._$AH,cr=e=>{e._$AR(),e._$AA.remove()},lr=(e,t,n)=>{let r=new Map;for(let i=t;i<=n;i++)r.set(e[i],i);return r},R=er(class extends tr{constructor(e){if(super(e),e.type!==dn.CHILD)throw Error(`repeat() can only be used in text expressions`)}dt(e,t,n){let r;n===void 0?n=t:t!==void 0&&(r=t);let i=[],a=[],o=0;for(let t of e)i[o]=r?r(t,o):o,a[o]=n(t,o),o++;return{values:a,keys:i}}render(e,t,n){return this.dt(e,t,n).values}update(e,[t,n,r]){let i=sr(e),{values:a,keys:o}=this.dt(t,n,r);if(!Array.isArray(i))return this.ut=o,a;let s=this.ut??=[],c=[],l,u,d=0,f=i.length-1,p=0,m=a.length-1;for(;d<=f&&p<=m;)if(i[d]===null)d++;else if(i[f]===null)f--;else if(s[d]===o[p])c[p]=L(i[d],a[p]),d++,p++;else if(s[f]===o[m])c[m]=L(i[f],a[m]),f--,m--;else if(s[d]===o[m])c[m]=L(i[d],a[m]),I(e,c[m+1],i[d]),d++,m--;else if(s[f]===o[p])c[p]=L(i[f],a[p]),I(e,i[d],i[f]),f--,p++;else if(l===void 0&&(l=lr(o,p,m),u=lr(s,d,f)),l.has(s[d])){if(l.has(s[f])){let t=u.get(o[p]),n=t===void 0?null:i[t];if(n===null){let t=I(e,i[d]);L(t,a[p]),c[p]=t}else c[p]=L(n,a[p]),I(e,i[d],n),i[t]=null;p++}else cr(i[f]),f--}else cr(i[d]),d++;for(;p<=m;){let t=I(e,c[m+1]);L(t,a[p]),c[p++]=t}for(;d<=f;){let e=i[d++];e!==null&&cr(e)}return this.ut=o,or(e,c),O}}),ur=e`
  :host {
    --ea-radius: var(--ha-card-border-radius, 12px);
    --ea-radius-sm: 8px;
    --ea-fill: color-mix(in srgb, var(--secondary-text-color) 8%, transparent);
    --ea-fill-strong: color-mix(in srgb, var(--secondary-text-color) 14%, transparent);
    --ea-fill-primary: color-mix(in srgb, var(--primary-color) 10%, transparent);
    --ea-ok: var(--success-color);
    --ea-warn: var(--warning-color);
    --ea-err: var(--error-color);
    --ea-info: var(--info-color);
    --ea-ok-text: color-mix(in srgb, var(--ea-ok) 50%, var(--primary-text-color));
    --ea-warn-text: color-mix(in srgb, var(--ea-warn) 50%, var(--primary-text-color));
    --ea-err-text: color-mix(in srgb, var(--ea-err) 50%, var(--primary-text-color));
    --ea-info-text: color-mix(in srgb, var(--ea-info) 50%, var(--primary-text-color));
    --ea-border: var(--divider-color);
    --ea-border-strong: color-mix(in srgb, var(--primary-text-color) 22%, transparent);
    --ea-surface: var(--card-background-color, var(--ha-card-background));
    --ea-shadow-pop: 0 1px 3px rgb(0 0 0 / 12%), 0 8px 24px rgb(0 0 0 / 22%);
    --ea-shadow-lift: 0 2px 6px rgb(0 0 0 / 14%), 0 14px 36px rgb(0 0 0 / 25%);
    --ea-space-1: 4px;
    --ea-space-2: 8px;
    --ea-space-3: 12px;
    --ea-space-4: 16px;
    --ea-space-5: 20px;
    --ea-space-6: 24px;
    --ea-font-xs: 11px;
    --ea-font-sm: 12px;
    --ea-font-md: 14px;
    --ea-font-lg: 16px;
    --ea-font-xl: 20px;
    --ea-font-display: 40px;
    --ea-touch: 44px;
  }
`,dr=e`
  :host {
    display: block;
    color: var(--primary-text-color);
    background: var(--primary-background-color, transparent);
  }
  .wrap {
    max-width: 1200px;
    margin: 0 auto;
    padding: var(--ea-space-4) var(--ea-space-4) 48px;
    box-sizing: border-box;
  }
  .header {
    display: flex;
    align-items: flex-start;
    justify-content: space-between;
    gap: var(--ea-space-4);
    margin-bottom: var(--ea-space-4);
  }
  .header h1 {
    margin: 0 0 2px;
    font-size: var(--ea-font-xl);
    font-weight: 500;
    letter-spacing: 0;
  }
  .muted {
    color: var(--secondary-text-color);
    font-size: var(--ea-font-sm);
    line-height: 1.45;
  }
  .small-text {
    font-size: var(--ea-font-xs);
    line-height: 1.45;
  }
  .card {
    background: var(--ea-surface);
    border: 1px solid var(--ea-border);
    border-radius: var(--ea-radius);
    padding: var(--ea-space-4);
    margin-bottom: var(--ea-space-4);
    box-sizing: border-box;
  }
  .card h2 {
    margin: 0 0 var(--ea-space-3);
    font-size: var(--ea-font-lg);
    font-weight: 500;
    display: flex;
    align-items: center;
    gap: var(--ea-space-2);
    flex-wrap: wrap;
  }
  .card h3 {
    margin: var(--ea-space-4) 0 var(--ea-space-2);
    font-size: var(--ea-font-md);
    font-weight: 500;
  }
  .row {
    display: flex;
    align-items: center;
    gap: var(--ea-space-2);
  }
  .row.between {
    justify-content: space-between;
  }
  .row.wrap {
    flex-wrap: wrap;
  }
  .toolbar {
    margin-bottom: var(--ea-space-4);
    flex-wrap: wrap;
    gap: var(--ea-space-2);
  }
  .actions {
    display: flex;
    gap: var(--ea-space-2);
    flex-wrap: wrap;
    align-items: center;
  }
  .form-grid {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(240px, 1fr));
    gap: var(--ea-space-3);
  }
  .field {
    display: flex;
    flex-direction: column;
    gap: var(--ea-space-1);
    min-width: 0;
  }
  .field > span,
  .field-label {
    font-size: var(--ea-font-sm);
    color: var(--secondary-text-color);
  }
  .checkbox-field {
    flex-direction: row;
    align-items: center;
    gap: var(--ea-space-2);
    min-height: var(--ea-touch);
  }
  .input {
    width: 100%;
    box-sizing: border-box;
    min-height: 40px;
    padding: 8px 10px;
    border-radius: var(--ea-radius-sm);
    border: 1px solid var(--ea-border);
    background: var(--ea-surface);
    color: var(--primary-text-color);
    font: inherit;
    font-size: var(--ea-font-md);
  }
  .input:focus-visible,
  .btn:focus-visible,
  summary:focus-visible {
    outline: 2px solid var(--primary-color);
    outline-offset: 2px;
  }
  .input:disabled {
    opacity: 0.65;
  }
  .btn {
    cursor: pointer;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    gap: 6px;
    min-height: 36px;
    border: 1px solid transparent;
    border-radius: var(--ea-radius-sm);
    padding: 7px 14px;
    font: inherit;
    font-size: var(--ea-font-md);
    background: var(--primary-color);
    color: var(--text-primary-color, #fff);
    box-sizing: border-box;
  }
  .btn.secondary {
    background: var(--ea-fill);
    color: var(--primary-text-color);
    border-color: var(--ea-border);
  }
  .btn.ghost {
    background: transparent;
    color: var(--primary-text-color);
    border-color: var(--ea-border);
  }
  .btn.danger {
    background: color-mix(in srgb, var(--ea-err) 14%, transparent);
    color: var(--ea-err-text);
    border-color: color-mix(in srgb, var(--ea-err) 35%, transparent);
  }
  .btn.small {
    min-height: 32px;
    padding: 5px 10px;
    font-size: var(--ea-font-sm);
  }
  .btn:disabled {
    opacity: 0.55;
    cursor: default;
  }
  .btn ha-icon {
    --mdc-icon-size: 18px;
  }
  .banner {
    padding: var(--ea-space-2) var(--ea-space-3);
    border-radius: var(--ea-radius-sm);
    margin-bottom: var(--ea-space-3);
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: var(--ea-space-3);
    font-size: var(--ea-font-md);
    line-height: 1.4;
  }
  .banner.error {
    background: color-mix(in srgb, var(--ea-err) 12%, transparent);
    color: var(--ea-err-text);
  }
  .banner.success {
    background: color-mix(in srgb, var(--ea-ok) 14%, transparent);
    color: var(--ea-ok-text);
  }
  .badge {
    display: inline-flex;
    align-items: center;
    padding: 2px 8px;
    border-radius: 999px;
    font-size: var(--ea-font-xs);
    line-height: 1.5;
    background: var(--ea-fill);
    color: var(--secondary-text-color);
    border: 1px solid transparent;
    white-space: nowrap;
  }
  .badge.ok {
    background: color-mix(in srgb, var(--ea-ok) 14%, transparent);
    color: var(--ea-ok-text);
  }
  .badge.warn {
    background: color-mix(in srgb, var(--ea-warn) 16%, transparent);
    color: var(--ea-warn-text);
  }
  .badge.bad {
    background: color-mix(in srgb, var(--ea-err) 14%, transparent);
    color: var(--ea-err-text);
  }
  .badge.info {
    background: color-mix(in srgb, var(--ea-info) 14%, transparent);
    color: var(--ea-info-text);
  }
  .ok {
    color: var(--ea-ok-text);
  }
  .warn {
    color: var(--ea-warn-text);
  }
  .err {
    color: var(--ea-err-text);
  }
  .profile-card .profile-name {
    font-size: var(--ea-font-lg);
    font-weight: 500;
    display: flex;
    align-items: center;
    gap: var(--ea-space-2);
    flex-wrap: wrap;
    margin-bottom: var(--ea-space-1);
  }
  .stats {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
    gap: var(--ea-space-3);
    margin-top: var(--ea-space-3);
  }
  .stats > div {
    display: flex;
    flex-direction: column;
    gap: 2px;
    min-width: 0;
  }
  .stat-label {
    font-size: var(--ea-font-xs);
    color: var(--secondary-text-color);
  }
  .stat-value {
    font-size: var(--ea-font-lg);
    overflow-wrap: anywhere;
  }
  .axis-card,
  .provider-card {
    padding: var(--ea-space-3);
    margin-top: var(--ea-space-3);
    border: 1px solid var(--ea-border);
    border-radius: var(--ea-radius-sm);
    background: color-mix(in srgb, var(--secondary-text-color) 4%, transparent);
  }
  .axes-stack {
    display: flex;
    flex-direction: column;
    gap: 0;
  }
  .levels {
    margin-top: var(--ea-space-3);
    display: flex;
    flex-direction: column;
    gap: var(--ea-space-2);
  }
  .level-row {
    display: flex;
    gap: var(--ea-space-2);
    align-items: center;
  }
  .level-row .input {
    flex: 1;
  }
  .table-wrap {
    overflow-x: auto;
    margin-top: var(--ea-space-3);
    max-height: 520px;
    overflow-y: auto;
    border: 1px solid var(--ea-border);
    border-radius: var(--ea-radius-sm);
  }
  .grid-table {
    width: 100%;
    border-collapse: collapse;
    font-size: var(--ea-font-sm);
  }
  .grid-table th,
  .grid-table td {
    text-align: left;
    padding: 8px 10px;
    border-bottom: 1px solid var(--ea-border);
    vertical-align: middle;
  }
  .grid-table tr:last-child td {
    border-bottom: none;
  }
  .grid-table th {
    position: sticky;
    top: 0;
    background: var(--ea-surface);
    color: var(--secondary-text-color);
    font-weight: 500;
    z-index: 1;
  }
  .readings-input {
    min-width: 180px;
  }
  .watts-cell {
    white-space: nowrap;
  }
  .issue-list,
  .plan-list,
  .plain-list {
    margin: var(--ea-space-2) 0 0;
    padding-left: 20px;
    font-size: var(--ea-font-sm);
    line-height: 1.5;
  }
  .issue-list li,
  .plan-list li,
  .plain-list li {
    margin-bottom: var(--ea-space-1);
  }
  .plain-list {
    list-style: none;
    padding-left: 0;
  }
  .plan-list li {
    margin-bottom: var(--ea-space-2);
  }
  .power-value {
    font-size: var(--ea-font-display);
    font-weight: 500;
    line-height: 1.1;
    margin-bottom: var(--ea-space-2);
  }
  .kv-table {
    border-collapse: collapse;
    font-size: var(--ea-font-sm);
  }
  .kv-table th,
  .kv-table td {
    text-align: left;
    padding: 3px 8px 3px 0;
    vertical-align: top;
  }
  .source-row {
    padding: var(--ea-space-2) 0;
    border-top: 1px solid var(--ea-border);
    gap: var(--ea-space-3);
    align-items: flex-start;
    flex-wrap: wrap;
  }
  .source-row:first-of-type {
    border-top: none;
  }
  .snapshot pre {
    background: var(--ea-fill);
    padding: var(--ea-space-3);
    border-radius: var(--ea-radius-sm);
    overflow: auto;
    max-height: 320px;
    font-size: var(--ea-font-xs);
  }
  details {
    margin-top: var(--ea-space-2);
  }
  summary {
    cursor: pointer;
    font-size: var(--ea-font-sm);
    color: var(--secondary-text-color);
    min-height: 28px;
    display: flex;
    align-items: center;
  }
  .empty-state {
    text-align: left;
    color: var(--secondary-text-color);
    font-size: var(--ea-font-md);
    line-height: 1.5;
  }
  .value-inline {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    flex-wrap: wrap;
  }
  @media (prefers-reduced-motion: reduce) {
    * {
      animation: none !important;
      transition: none !important;
    }
  }
`;function z(e){return JSON.stringify(Object.keys(e||{}).sort().map(t=>[t,e[t]]))}function ei(e){let t=String(e??``).split(`,`).map(e=>e.trim()).filter(e=>e!==``);if(t.length===0)return{readings:[],watts:null,error:!1,empty:!0};let n=[];for(let e of t){let t=Number(e);if(!Number.isFinite(t)||t<0)return{readings:[],watts:null,error:!0,empty:!1};n.push(t)}return{readings:n,watts:n.reduce((e,t)=>e+t,0)/n.length,error:!1,empty:!1}}function ti(e){if(e.some(e=>e.levels.length===0))return[];let t=[{}];for(let n of e){let e=[];for(let r of t)for(let t of n.levels)e.push({...r,[n.id]:t});t=e}return t}function ni(e){return e.reduce((e,t)=>e*Math.max(1,t.levels.length),1)}function B(e,t){return Object.entries(e||{}).sort((e,n)=>String(t[e[0]]||e[0]).localeCompare(String(t[n[0]]||n[0]))).map(([e,n])=>`${t[e]||e}: ${n}`).join(`, `)}function ri(e,t){let n={};for(let r of ti(e)){let e=z(r),i=t?.[e];n[e]=i?{...i,coordinate:r}:{coordinate:r,text:``,readings:[],watts:null,error:!1}}return n}function ii(e){let t={};for(let n of e||[]){let e=n.readings&&n.readings.length>0?n.readings.map(Number):n.watts!==null&&n.watts!==void 0?[Number(n.watts)]:[],r=e.length>0?e.reduce((e,t)=>e+t,0)/e.length:null;t[z(n.coordinate)]={coordinate:n.coordinate,text:e.join(`, `),readings:e,watts:r,error:!1}}return t}function ai(){return globalThis.crypto&&typeof globalThis.crypto.randomUUID==`function`?globalThis.crypto.randomUUID():`id-${Math.random().toString(36).slice(2)}-${Date.now().toString(36)}`}function oi(e=`categorical`){return{id:ai(),label:e===`numeric`?`Level`:`State`,kind:e,source_entity:``,attribute:``,unit:``,levels:e===`numeric`?[`0`,`100`]:[`off`,`on`]}}function si(){return{axes:[],breakdown_axis_id:null,power_entity:``,energy_entity:``,power_unit:``,energy_unit:``,accounting_mode:`read_only`,provider:`thermalaccountant`,source_id:``}}function ci(e){let t=si();return e===`table`&&(t.axes=[oi(`categorical`)]),{id:null,type:e,name:``,enabled:!0,organization:{area_id:``,device_id:``,target_entity:``},config:t}}function li(e){return(e.axes||[]).map(e=>{let t=(e.levels||[]).map(e=>String(e).trim()).filter(e=>e!==``),n;if(e.kind===`numeric`){n=[];for(let e of t){let t=Number(e);Number.isFinite(t)&&n.push(t)}}else n=t;return{id:e.id,label:(e.label||``).trim()||e.id,kind:e.kind,source_entity:(e.source_entity||``).trim(),attribute:(e.attribute||``).trim()||null,unit:(e.unit||``).trim()||null,levels:n}})}function ui(e,t={}){let n=e.config;if(e.type===`external_energy`)return{power_entity:(n.power_entity||``).trim()||null,energy_entity:(n.energy_entity||``).trim()||null,power_unit:(n.power_unit||``).trim()||null,energy_unit:(n.energy_unit||``).trim()||null,accounting_mode:n.accounting_mode||`read_only`};if(e.type===`estimator`)return{provider:(n.provider||``).trim(),source_id:(n.source_id||``).trim()};let r=li(n).map(e=>({id:e.id,label:e.label,kind:e.kind,source_entity:e.source_entity,attribute:e.attribute,unit:e.unit,levels:e.levels})),i=[];for(let e of Object.values(t))e.readings&&e.readings.length!==0&&!e.error&&i.push({coordinate:e.coordinate,readings:e.readings});return{axes:r,cells:i,breakdown_axis_id:n.breakdown_axis_id||null}}function di(e){let t=e.config||{},n=ci(e.type||`table`);n.id=e.id,n.name=e.name||``,n.enabled=e.enabled!==!1,n.organization={area_id:e.organization?.area_id||``,device_id:e.organization?.device_id||``,target_entity:e.organization?.target_entity||``};let r={};return n.type===`external_energy`?(n.config.power_entity=t.power_entity||``,n.config.energy_entity=t.energy_entity||``,n.config.power_unit=t.power_unit||``,n.config.energy_unit=t.energy_unit||``,n.config.accounting_mode=t.accounting_mode||`read_only`):n.type===`estimator`?(n.config.provider=t.provider||`thermalaccountant`,n.config.source_id=t.source_id||``):(n.config.axes=(t.axes||[]).map(e=>({id:e.id,label:e.label||``,kind:e.kind,source_entity:e.source_entity||``,attribute:e.attribute||``,unit:e.unit||``,levels:(e.levels||[]).map(e=>String(e))})),n.config.breakdown_axis_id=t.breakdown_axis_id||null,r=ii(t.cells)),{draft:n,cells:r}}function ea(e,t){let n={type:`energyaccountant/save_profile`,profile_type:e.type||`table`,name:e.name.trim(),enabled:!!e.enabled,organization:{area_id:e.organization.area_id.trim()||null,device_id:e.organization.device_id.trim()||null,target_entity:e.organization.target_entity.trim()||null},config:t};return e.id&&(n.profile_id=e.id),n}function ta(e,t,n){let r=ci(`estimator`);return r.name=n||t||``,r.config.provider=e||`thermalaccountant`,r.config.source_id=t||``,r}var na=`en-GB`;function V(e,t=2){if(e==null||e===``)return`-`;let n=typeof e==`number`?e:Number(e);return Number.isFinite(n)?new Intl.NumberFormat(na,{maximumFractionDigits:t}).format(n):`-`}function ra(e,t=1){if(e==null)return`-`;let n=typeof e==`number`?e:Number(e);return Number.isFinite(n)?`${V(n*100,t)}%`:`-`}function H(e,t=2){return e==null?`-`:`${V(e,t)} W`}function U(e,t=3){return e==null?`-`:`${V(e,t)} kWh`}function W(e){if(typeof e!=`string`||!e)return``;let t=new Date(e);return Number.isNaN(t.getTime())?e:new Intl.DateTimeFormat(na,{dateStyle:`medium`,timeStyle:`short`}).format(t)}function ia(e){let t=e=>String(e).padStart(2,`0`);return`${e.getFullYear()}-${t(e.getMonth()+1)}-${t(e.getDate())}T${t(e.getHours())}:${t(e.getMinutes())}`}function G(e,t=new Date){return ia(new Date(t.getTime()-e*24*3600*1e3))}function K(e){return new Date(e)}function q(e){try{return JSON.stringify(e)}catch{return String(e)}}var J={en:{"panel.title":`EnergyAccountant`,"panel.subtitle":`Table profiles, provider accounting, residual and calibration`,"panel.loading":`Loading profiles...`,"common.back":`Back to profiles`,"common.save":`Save profile`,"common.saving":`Saving...`,"common.validate":`Validate`,"common.refresh_preview":`Refresh preview`,"common.dismiss":`Dismiss`,"common.remove":`Remove`,"common.add":`Add`,"common.close":`Close`,"common.none":`none`,"common.view_snapshot":`View snapshot`,"common.unknown":`unknown`,"panel.issue_click_to_see":`Show details`,"panel.profiles_count":`{count} profile(s)`,"panel.new_table":`New table profile`,"panel.new_external":`New external provider`,"panel.refresh_providers":`Refresh providers`,"list.no_profiles":`No profiles yet. Create a table profile, an external provider, or add an estimator source from the Providers card.`,"list.type.table":`Table profile`,"list.type.external_energy":`External provider`,"list.type.estimator":`Estimator provider`,"list.revision":`Revision {revision} ({count} saved)`,"list.breakdown_selected":`breakdown selected`,"list.ownership":`Ownership: {ownership}`,"list.ownership_group":`Power: {power}, Energy: {energy}`,"list.power":`Power`,"list.energy":`Energy`,"list.generation":`Generation`,"list.disabled":`Disabled`,"list.unavailable":`Unavailable: {reason}`,"list.edit":`Edit`,"list.enable":`Enable`,"list.disable":`Disable`,"list.delete":`Delete`,"list.delete_confirm":`Delete profile "{name}"? Its revision history and totals will be removed.`,"list.deleted":`Profile deleted.`,"list.toggle_failed":`Could not update profile.`,"profile.section":`Profile`,"profile.name":`Name`,"profile.name_placeholder":`Living room pump`,"profile.enabled":`Accounting enabled`,"profile.area":`Area ID (organization suggestion)`,"profile.area_placeholder":`garage`,"profile.target":`Target entity (organization metadata)`,"profile.target_placeholder":`switch.pump`,"profile.metadata_note":`Organization metadata never determines identity. Entity IDs stay stable from the profile UUID and source IDs.`,"profile.saved":`Profile saved.`,"profile.save_blocked":`Save blocked by validation errors.`,"profile.name_required":`Profile name is required.`,"profile.cell_invalid":`Cell "{coordinate}" has invalid readings.`,"axes.title":`Axes`,"axes.add":`Add axis`,"axes.remove":`Remove axis`,"axes.empty":`Add at least one axis.`,"axes.axis_index":`Axis {index}`,"axes.label":`Label`,"axes.label_placeholder":`Brightness`,"axes.kind":`Kind`,"axes.kind_categorical":`Categorical (exact match)`,"axes.kind_numeric":`Numeric (interpolated, clamped)`,"axes.source":`Source entity`,"axes.source_placeholder":`light.living_room`,"axes.attribute":`Attribute (optional)`,"axes.attribute_placeholder":`brightness`,"axes.unit":`Unit label (optional)`,"axes.unit_placeholder":`%`,"axes.levels_numeric":`Measured levels (sorted, clamped outside range)`,"axes.levels_categorical":`Levels in explicit order (exact state match)`,"axes.add_level":`Add level`,"axes.no_levels":`No levels yet.`,"axes.live_choose":`Choose a source entity`,"axes.live_missing":`Entity not found`,"axes.live_current":`Current: {value}`,"axes.live_attribute_missing":`(attribute missing)`,"axes.max_axes":`A table profile supports at most 4 axes.`,"breakdown.title":`Breakdown`,"breakdown.axis":`Breakdown axis`,"breakdown.none":`None`,"breakdown.hint":`Only a categorical axis can be the breakdown. Child energy sensors sum to the parent total; energy accrued before a breakdown is selected (or from a previous breakdown) is kept in an Unattributed child. Adding both the parent and children to the Energy dashboard double counts.`,"measurements.title":`Measurements`,"measurements.rebuild":`Rebuild grid`,"measurements.hint":`The grid is generated from axis levels. Enter one or more watt readings per cell separated by commas; multiple readings are averaged.`,"measurements.coordinate":`State / coordinate`,"measurements.readings":`Readings (W, comma separated)`,"measurements.average":`Average`,"measurements.placeholder":`e.g. 12.5, 13.1`,"measurements.no_cells":`No grid cells. Add axis levels to generate the measurement grid.`,"measurements.grid_too_large":`The grid would have {count} cells; the limit is {max}. Reduce axis levels.`,"measurements.confirm_large":`This grid has {count} cells, which is large to measure and edit. Continue?`,"measurements.invalid":`invalid`,"validation.title":`Validation`,"validation.waiting":`Waiting for validation...`,"validation.valid":`Valid`,"validation.invalid":`Invalid`,"validation.grid_size":`Grid size: {count} cells`,"validation.no_issues":`No validation issues.`,"validation.fix_errors":`Fix validation errors first.`,"plan.title":`Measurement plan`,"plan.waiting":`Waiting for the measurement plan...`,"plan.fix_errors":`Fix validation errors to generate a measurement plan.`,"plan.summary":`{measured} of {total} cells measured, {missing} missing.`,"plan.all_measured":`All grid cells have measurements.`,"plan.showing_first":`Showing the first {shown} of {total} missing cells.`,"plan.step":`{label} ({target}) = {level}`,"preview.title":`Live preview`,"preview.waiting":`Waiting for live preview...`,"preview.failed":`Preview failed: {error}`,"preview.not_applicable":`Not applicable for this profile type.`,"preview.missing_corners":`Missing corner(s):`,"status.complete":`complete`,"status.incomplete":`incomplete`,"status.reference_unavailable":`reference unavailable`,"status.not_configured":`not configured`,"status.proposed":`proposed`,"status.approved":`approved`,"status.rejected":`rejected`,"reason.missing_input":`Missing input`,"reason.invalid_input":`Invalid input`,"reason.unmatched_level":`State does not match a level`,"reason.missing_corner":`Missing measurement for a required grid corner`,"reason.invalid_config":`Fix validation errors first`,"reason.disabled":`Profile is disabled`,"reason.no_power_entity":`No power entity`,"reason.no_energy_entity":`No energy entity`,"reason.unsupported_unit":`Unsupported unit`,"reason.source_missing":`Provider source is missing`,"reason.provider_missing":`Provider is not loaded`,"reason.provider_unknown":`Unknown provider`,"reason.provider_unavailable":`Provider unavailable`,"reason.version_mismatch":`Provider contract or model version mismatch`,"reason.model_version_missing":`Provider model version is missing`,"reason.calibration_schema_missing":`Provider calibration schema is missing`,"reason.no_estimate":`Provider has no estimate`,"reason.reference_missing":`Reference entity is missing or unavailable`,"reason.reference_invalid":`Reference value is invalid`,"reason.not_configured":`Reference is not configured`,"reason.not_applicable":`Not applicable for this profile type`,"reason.negative_residual":`Negative residual`,"reason.concurrent_source_change":`Concurrent source change`,"reason.incomplete_coverage":`Incomplete coverage`,"reason.reference_unavailable":`Reference unavailable`,"reason.weak_excitation":`Weak excitation`,"reason.unexplained_change":`Unexplained household change`,"reason.insufficient_evidence":`Insufficient evidence`,"reason.no_meaningful_change":`No meaningful change`,"reason.outlier_window":`Outlier window`,"external.title":`External energy provider`,"external.power_entity":`Power entity (external)`,"external.energy_entity":`Energy entity (external)`,"external.power_placeholder":`sensor.plug_power`,"external.energy_placeholder":`sensor.plug_energy`,"external.mode":`Accounting mode`,"external.mode_read_only":`Read-only: use external energy sensor`,"external.mode_own_energy":`Own energy: accrue EnergyAccountant energy from external power`,"external.power_unit":`Power unit override (optional)`,"external.power_unit_placeholder":`from sensor attribute (W, kW)`,"external.energy_unit":`Energy unit override (optional)`,"external.energy_unit_placeholder":`from sensor attribute (Wh, kWh)`,"external.hint_read_only":`Ownership: the external energy sensor is used read-only and is never duplicated. The external power sensor is an optional read-only reference. EnergyAccountant creates no energy sensor for this profile.`,"external.hint_own_energy":`Ownership: power comes from the external power sensor (read-only reference); EnergyAccountant owns the new cumulative energy sensor accrued from that power. Supplying an external energy sensor in this mode is invalid.`,"estimator.title":`Estimator provider source`,"estimator.provider":`Provider`,"estimator.provider_placeholder":`thermalaccountant`,"estimator.source_id":`Source ID`,"estimator.source_placeholder":`group:...`,"estimator.hint":`Ownership: EnergyAccountant owns the power and cumulative energy sensors for this physical source. A compressor group or standalone exterior unit is one physical source regardless of rooms. A new source ID starts a new series; totals are never transferred automatically, and provider reloads or missing estimates create gaps without invented energy.`,"trainer.title":`Trainer`,"trainer.hint":`Learn a proposed watts table over the current axis levels from recorder history. Nothing applies automatically: approval creates a new revision and prior revisions stay available. The trainer needs a reference entity in settings and subtracts other enabled profiles' energy.`,"trainer.start":`Trainer start`,"trainer.end":`Trainer end`,"trainer.window":`Window seconds`,"trainer.run":`Train proposal from history`,"trainer.running":`Training...`,"trainer.proposal_created":`Proposal created`,"trainer.rejected":`Training rejected`,"trainer.proposals":`Proposals`,"trainer.no_proposals":`No trainer proposals for this profile.`,"trainer.approve":`Approve as new revision`,"trainer.reject":`Reject`,"trainer.base_revision":`revision {revision} base`,"trainer.approved_revision":`{base} -> {approved} approved`,"trainer.cells_background":`{cells} proposed cells, background {background}, period {start} to {end}, window {window} s`,"trainer.diagnostics":`Diagnostics`,"trainer.approved_message":`Proposal approved as a new revision.`,"trainer.rejected_message":`Proposal rejected.`,"trainer.period_invalid":`Choose a trainer start and end time.`,"trainer.range_invalid":`Training period is invalid.`,"trainer.window_invalid":`Training window must be between 60 and 3600 seconds.`,"trainer.save_requires_saved":`Save the profile before training.`,"history.title":`Revisions`,"history.revision_line":`Revision {revision} - effective {effective}`,"history.no_revisions":`No revisions.`,"history.snapshot":`Revision {revision} snapshot`,"history.reset":`Reset energy total`,"history.external_readonly":`External energy is read-only`,"history.generations":`Accounting generations`,"history.no_generations":`No deliberate resets recorded.`,"history.generation_closed":`Generation {generation} closed at {reset_at} with {kwh} kWh - new generation {new_generation}`,"history.reset_confirm":`Reset the cumulative energy total for this profile? A new accounting generation is recorded, and historical totals remain in generation history.`,"history.reset_done":`Energy total reset in a new generation.`,"providers.title":`Providers`,"providers.available":`Available`,"providers.unavailable":`Unavailable: {reason}`,"providers.none":`No estimator provider is registered. ThermalAccountant exposes its electrical estimator through hass.data["thermalaccountant"]["electrical_estimator"] when loaded.`,"providers.contract":`contract {contract}, model {model}, supported {supported}`,"providers.sources":`{count} source(s), reloads: {reloads}. Compressor groups and standalone units are physical sources; rooms never define accounting identity.`,"providers.no_sources":`Provider reports no sources.`,"providers.add_estimator":`Add estimator profile`,"providers.profile_badge":`Profile: {name}`,"providers.no_estimate":`No estimate: {reason}`,"providers.mode":`mode {mode}`,"providers.missing":`missing: {missing}`,"providers.source_kind":`{kind} - {source_id}`,"providers.unknown":`unknown`,"reference.title":`Whole-house reference`,"reference.power":`Reference power entity`,"reference.energy":`Reference energy entity`,"reference.power_placeholder":`sensor.house_power`,"reference.energy_placeholder":`sensor.house_energy`,"reference.save":`Save reference settings`,"reference.saved":`Reference settings saved.`,"reference.loading":`Reference status is loading.`,"reference.not_configured":`No reference power entity configured. Set one above to see live residual. The reference validates and observes; it never assigns residual energy to profiles.`,"reference.label_power":`Reference power`,"reference.label_modeled":`Modeled loads`,"reference.label_residual":`Live residual`,"reference.incomplete":`Residual is incomplete. Missing loads:`,"reference.observe_hint":`The reference observes and validates; residual energy is never assigned to profiles.`,"reconcile.title":`Period reconciliation`,"reconcile.start":`Start`,"reconcile.end":`End`,"reconcile.run":`Run reconciliation`,"reconcile.hint":`Run a reconciliation to compare recorder statistics against profiles. Missing statistics remain missing.`,"reconcile.complete":`Complete`,"reconcile.incomplete":`Incomplete`,"reconcile.buckets":`{start} to {end} - {count} buckets`,"reconcile.label_reference":`Reference`,"reconcile.label_modeled":`Modeled`,"reconcile.label_residual":`Residual`,"reconcile.profile":`Profile`,"reconcile.entity":`Energy entity`,"reconcile.energy":`Energy`,"reconcile.coverage":`Coverage`,"reconcile.share":`Share of reference`,"reconcile.gaps":`Gaps`,"reconcile.stats":`Stats`,"reconcile.missing":`missing`,"reconcile.ok":`ok`,"reconcile.no_profiles":`No enabled profiles.`,"reconcile.missing_stats":`Missing statistics remain missing:`,"reconcile.gaps_title":`Coverage gaps:`,"reconcile.showing_gaps":`Showing first {shown} of {total} gaps.`,"reconcile.choose_period":`Choose a reconciliation start and end time.`,"reconcile.invalid_period":`Reconciliation period is invalid.`,"calibration.title":`Feedback calibration`,"calibration.hint":`Calibration adjusts declared provider parameters using reference evidence where this source is distinguishable from other loads. Proposals stay within provider bounds, use shrinkage toward the current calibration, and never apply automatically. Accepted calibration changes future estimates only; historical totals stay fixed and are resent after provider reloads.`,"calibration.no_info":`No calibration information yet.`,"calibration.info":`Provider {provider} source {source_id} - generation {generation}.`,"calibration.accepted":`Accepted parameters: {parameters} (applied {applied_at}).`,"calibration.defaults":`No accepted calibration; provider defaults are in use.`,"calibration.evidence":`Evidence: {usable} usable of {total} samples, {pending} pending proposal(s).`,"calibration.unavailable":`Provider unavailable: {reason}.`,"calibration.parameter":`Parameter`,"calibration.default":`Default`,"calibration.min":`Min`,"calibration.max":`Max`,"calibration.shrinkage":`Shrinkage`,"calibration.description":`Description`,"calibration.propose":`Propose calibration from reference evidence`,"calibration.evaluating":`Evaluating...`,"calibration.proposal_created":`Calibration proposal created`,"calibration.proposal_rejected":`Calibration proposal rejected`,"calibration.current_proposed":`Current {current} -> proposed {proposed}`,"calibration.generation_badge":`generation {base}`,"calibration.generation_approved":`{base} -> {approved} approved`,"calibration.approve":`Approve calibration`,"calibration.reject":`Reject`,"calibration.proposals":`Calibration proposals`,"calibration.no_proposals":`No calibration proposals for this source.`,"calibration.conditions":`Evidence conditions and diagnostics`,"calibration.approved_message":`Calibration approved. Future estimates use the new calibration; historical totals are unchanged.`,"calibration.rejected_message":`Calibration proposal rejected.`,"calibration.requires_saved":`Save the profile before proposing calibration.`,"diagnostics.samples":`Samples: {valid} valid of {total} windows; excluded {excluded}`,"diagnostics.background":`Background: {value} at {coordinate}`,"diagnostics.background_unknown":`not identifiable`,"diagnostics.fit_error":`Fit error: RMSE {rmse} W, MAE {mae} W, R2 {r2}`,"diagnostics.holdout_error":`Holdout error: RMSE {rmse} W, MAE {mae} W`,"diagnostics.collinearity":`Collinearity: max |r| {corr}, rank {rank}/{observed}, rank deficient {deficient}`,"diagnostics.confounded_axes":`Confounded axes: {pairs}`,"diagnostics.unobserved_levels":`Unobserved levels: {levels}`,"diagnostics.unobserved_cells":`Unobserved cells: {count}`,"diagnostics.context_terms":`Context terms: {terms}`,"diagnostics.dropped_context_terms":`Dropped context terms: {terms}`,"diagnostics.measurement_comparison":`Measurement comparison: {count} cells, max diff {difference} W`,"diagnostics.outliers":`Robust fit downweighted {count} outlier(s)`,"diagnostics.proposed_cells":`Proposed cells: {count}`,"diagnostics.generation":`Generation: {generation}`,"diagnostics.model_contract":`Model/contract: {model} / {contract}`,"diagnostics.observed_scale":`Observed scale ratio: {ratio}`,"diagnostics.achievable_range":`Achievable bounds response ratio: {low} to {high}`,"diagnostics.current_parameters":`Current parameters: {parameters}`,"diagnostics.pre_shrink":`Pre-shrink parameters: {parameters}`,"diagnostics.proposed_parameters":`Proposed parameters: {parameters}`,"diagnostics.shrinkage":`Shrinkage: {shrinkage}`,"diagnostics.bounds":`Bounds: {bounds}`,"diagnostics.best_fit_error":`Best fit response error: {error}`,"diagnostics.model_eval":`Provider model evaluations: {count}`,"diagnostics.evidence":`Evidence: {used} used of {total} samples; excluded {excluded}`,"diagnostics.period":`Evidence period: {start} to {end}`,"diagnostics.modes":`Modes: {modes}, confidence: {confidence}`,"diagnostics.predicted_observed":`Predicted power: {pred_min} to {pred_max} W; observed: {obs_min} to {obs_max} W`,"diagnostics.part_load":`Part load: {pl_min} to {pl_max}; delivered: {del_min} to {del_max} W`,"diagnostics.observed_missing":`-`}};function aa(e,t,n=`en`){let r=(J[n]??J[n.split(`-`)[0]]??J.en)[e]??J.en[e]??e;if(t)for(let[e,n]of Object.entries(t))r=r.replaceAll(`{${e}}`,String(n));return r}function oa(e){return e?.language?e.language:typeof navigator<`u`&&navigator.language?navigator.language:`en`}function sa(e){let t=oa(e);return(e,n)=>aa(e,n,t)}function Y(e){return e&&typeof e==`object`&&!Array.isArray(e)?e:{}}function X(e){return typeof e==`number`&&Number.isFinite(e)?e:null}function Z(e){return Array.isArray(e)?e:[]}function ca(e,t){if(!e||Object.keys(e).length===0)return[];let n=Y(e.history),r=[],i=X(e.valid_sample_count)??X(e.sample_count)??`-`,a=X(e.sample_count)??X(n.requested_windows)??`-`;if(r.push(t(`diagnostics.samples`,{valid:String(i),total:String(a),excluded:q(n.excluded_windows??{})})),`background_w`in e){let n=X(e.background_w);r.push(t(`diagnostics.background`,{value:n===null?t(`diagnostics.background_unknown`):`${V(n,2)} W`,coordinate:q(e.baseline_coordinate??{})}))}let o=Y(e.fit_error);Object.keys(o).length>0&&r.push(t(`diagnostics.fit_error`,{rmse:V(o.rmse_w,2),mae:V(o.mae_w,2),r2:o.r2===null||o.r2===void 0?`-`:V(o.r2,3)}));let s=Y(e.holdout_error);Object.keys(s).length>0&&r.push(t(`diagnostics.holdout_error`,{rmse:V(s.rmse_w,2),mae:V(s.mae_w,2)}));let c=Y(e.collinearity);Object.keys(c).length>0&&r.push(t(`diagnostics.collinearity`,{corr:V(c.max_abs_correlation,3),rank:String(c.rank??`-`),observed:String(c.observed_cell_count??`-`),deficient:String(c.rank_deficient??!1)}));let l=Z(e.confounded_axes);if(l.length>0){let e=l.map(e=>{let t=Y(e);return(Z(t.labels).length?Z(t.labels):Z(t.axes)).join(` / `)}).join(`; `);r.push(t(`diagnostics.confounded_axes`,{pairs:e}))}let u=Y(e.unobserved_levels);Object.keys(u).length>0&&r.push(t(`diagnostics.unobserved_levels`,{levels:q(u)}));let d=Z(Y(e.excitation).unobserved_cells);d.length>0&&r.push(t(`diagnostics.unobserved_cells`,{count:d.length}));let f=Z(e.context_terms);if(f.length>0){let e=f.map(e=>{let t=Y(e);return`${String(t.name)} ${V(t.coefficient_raw_w,3)} W/unit`}).join(`, `);r.push(t(`diagnostics.context_terms`,{terms:e}))}let p=Z(e.dropped_context_terms);if(p.length>0){let e=p.map(e=>{let t=Y(e);return`${String(t.name)} (${String(t.reason)})`}).join(`, `);r.push(t(`diagnostics.dropped_context_terms`,{terms:e}))}let m=Y(e.measurement_comparison),h=X(m.count)??0;h>0&&r.push(t(`diagnostics.measurement_comparison`,{count:h,difference:V(m.max_abs_difference_w,2)}));let g=X(e.outliers_downweighted)??0;return g>0&&r.push(t(`diagnostics.outliers`,{count:g})),e.proposed_cell_count!==void 0&&r.push(t(`diagnostics.proposed_cells`,{count:String(e.proposed_cell_count)})),r}function la(e,t){if(!e||Object.keys(e).length===0)return[];let n=[];e.current_generation!==void 0&&n.push(t(`diagnostics.generation`,{generation:String(e.current_generation)})),(e.model_version!==void 0||e.contract_version!==void 0)&&n.push(t(`diagnostics.model_contract`,{model:String(e.model_version??`?`),contract:String(e.contract_version??`?`)})),e.observed_scale_ratio!==void 0&&n.push(t(`diagnostics.observed_scale`,{ratio:V(e.observed_scale_ratio,4)}));let r=Z(e.achievable_ratio_range);r.length===2&&n.push(t(`diagnostics.achievable_range`,{low:V(r[0],4),high:V(r[1],4)})),e.current_parameters!==void 0&&n.push(t(`diagnostics.current_parameters`,{parameters:q(e.current_parameters)})),e.pre_shrink_parameters!==void 0&&n.push(t(`diagnostics.pre_shrink`,{parameters:q(e.pre_shrink_parameters)})),e.proposed_parameters!==void 0&&n.push(t(`diagnostics.proposed_parameters`,{parameters:q(e.proposed_parameters)})),e.shrinkage!==void 0&&n.push(t(`diagnostics.shrinkage`,{shrinkage:q(e.shrinkage)})),e.bounds!==void 0&&n.push(t(`diagnostics.bounds`,{bounds:q(e.bounds)})),e.best_fit_error!==void 0&&e.best_fit_error!==null&&n.push(t(`diagnostics.best_fit_error`,{error:V(e.best_fit_error,4)})),e.optimizer_evaluations!==void 0&&n.push(t(`diagnostics.model_eval`,{count:String(e.optimizer_evaluations)}));let i=Y(e.evidence);if(Object.keys(i).length>0){n.push(t(`diagnostics.evidence`,{used:String(i.used_samples??0),total:String(i.total_samples??0),excluded:q(i.excluded_samples??{})})),i.period_start&&n.push(t(`diagnostics.period`,{start:String(i.period_start),end:String(i.period_end??``)}));let e=Y(i.conditions);e.modes&&n.push(t(`diagnostics.modes`,{modes:q(e.modes),confidence:q(e.confidence??{})})),e.predicted_power_w&&n.push(t(`diagnostics.predicted_observed`,{pred_min:V(Y(e.predicted_power_w).min,1),pred_max:V(Y(e.predicted_power_w).max,1),obs_min:e.observed_power_w?V(Y(e.observed_power_w).min,1):t(`diagnostics.observed_missing`),obs_max:e.observed_power_w?V(Y(e.observed_power_w).max,1):t(`diagnostics.observed_missing`)})),e.part_load&&n.push(t(`diagnostics.part_load`,{pl_min:V(Y(e.part_load).min,3),pl_max:V(Y(e.part_load).max,3),del_min:e.delivered_w?V(Y(e.delivered_w).min,1):t(`diagnostics.observed_missing`),del_max:e.delivered_w?V(Y(e.delivered_w).max,1):t(`diagnostics.observed_missing`)}))}return typeof e.certainty_note==`string`&&n.push(e.certainty_note),n}function Q(e,t,n,r){var i=arguments.length,a=i<3?t:r===null?r=Object.getOwnPropertyDescriptor(t,n):r,o;if(typeof Reflect==`object`&&typeof Reflect.decorate==`function`)a=Reflect.decorate(e,t,n,r);else for(var s=e.length-1;s>=0;s--)(o=e[s])&&(a=(i<3?o(a):i>3?o(t,n,a):o(t,n))||a);return i>3&&a&&Object.defineProperty(t,n,a),a}var ua=256,da=1024,$=class extends P{constructor(...e){super(...e),this.view=`list`,this.profiles=[],this.providers=[],this.settings={reference_power_entity:``,reference_energy_entity:``},this.reference=null,this.residual=null,this.reconcileStart=G(1),this.reconcileEnd=G(0),this.reconcileReport=null,this.trainStart=G(7),this.trainEnd=G(0),this.trainWindow=`300`,this.trainingResult=null,this.trainBusy=!1,this.proposals=[],this.calibrationInfo=null,this.calibrationProposals=[],this.calibrationResult=null,this.calibrationBusy=!1,this.loading=!0,this.busy=!1,this.error=null,this.message=null,this.draft=null,this.cells={},this.validation=null,this.preview=null,this.revisions=[],this.revisionView=null,this.generationHistory=[],this.profileMeta=null,this._loaded=!1,this._refreshing=!1,this._refreshQueued=!1}static{this.styles=[ur,dr]}get hass(){return this._hass}set hass(e){let t=this._hass===void 0&&e!==void 0;this._hass=e,t&&!this._loaded&&(this._loaded=!0,this._loadAll()),this.requestUpdate()}disconnectedCallback(){super.disconnectedCallback(),this._stopTimers()}get t(){return sa(this._hass)}_reasonLabel(e,t){if(!e)return t(`common.unknown`);let n=`reason.${e}`,r=t(n);return r===n?e:r}_errorText(e){return e instanceof Error||e&&typeof e==`object`&&`message`in e&&typeof e.message==`string`?e.message:String(e)}_stopTimers(){this._previewTimer!==void 0&&(window.clearInterval(this._previewTimer),this._previewTimer=void 0),this._refreshTimer!==void 0&&(window.clearTimeout(this._refreshTimer),this._refreshTimer=void 0),this._residualTimer!==void 0&&(window.clearInterval(this._residualTimer),this._residualTimer=void 0)}_startPreviewTimer(){this._stopTimers(),this._previewTimer=window.setInterval(()=>{this.view===`edit`&&this.draft&&this._refreshDraft()},5e3)}_startResidualTimer(){this._residualTimer!==void 0&&window.clearInterval(this._residualTimer),this._residualTimer=this.view===`list`?window.setInterval(()=>{this.view===`list`&&this._refreshLive()},5e3):void 0}_scheduleRefresh(){this._refreshTimer!==void 0&&window.clearTimeout(this._refreshTimer),this._refreshTimer=window.setTimeout(()=>{this._refreshTimer=void 0,this._refreshDraft()},500)}async _ws(e){if(!this._hass)throw Error(`Home Assistant connection is not ready`);return await this._hass.callWS(e)}async _loadAll(e=!0){this._stopTimers(),e&&(this.loading=!0);try{let[e,t,n]=await Promise.all([this._ws({type:`energyaccountant/list_profiles`}),this._ws({type:`energyaccountant/list_providers`}).catch(()=>({providers:[]})),this._ws({type:`energyaccountant/get_settings`}).catch(()=>null)]);this.profiles=e.profiles||[],this.providers=t.providers||[],n&&(this.settings={reference_power_entity:n.settings?.reference_power_entity||``,reference_energy_entity:n.settings?.reference_energy_entity||``},this.reference=n.reference||null,this.residual=n.residual||null),this.error=null}catch(e){this.error=this._errorText(e)}this.loading=!1,this._startResidualTimer()}async _refreshLive(){if(this.view===`list`)try{let[e,t]=await Promise.all([this._ws({type:`energyaccountant/list_profiles`}),this._ws({type:`energyaccountant/get_settings`})]);if(this.view!==`list`)return;this.profiles=e.profiles||[],this.reference=t.reference||null,this.residual=t.residual||null}catch{}}async _refreshProviders(){try{let[e,t]=await Promise.all([this._ws({type:`energyaccountant/list_providers`}),this._ws({type:`energyaccountant/get_settings`})]);this.providers=e.providers||[],this.reference=t.reference||null,this.residual=t.residual||null,this.error=null}catch(e){this.error=this._errorText(e)}}async _refreshDraft(){if(this.view!==`edit`||!this.draft)return;if(this._refreshing){this._refreshQueued=!0;return}this._refreshing=!0;let e=this.draft,t=ui(e,this.cells),n=e.type||`table`,r=null,i=null;try{let e=[this._ws({type:`energyaccountant/validate_profile`,config:t,profile_type:n})];n===`table`&&e.push(this._ws({type:`energyaccountant/preview_profile`,config:t,profile_type:n}));let a=await Promise.all(e);r=a[0],i=n===`table`?a[1]:{available:!1,power_w:null,reason:`not_applicable`,unavailable_axes:[],missing_corners:[],resolved:{}}}catch(e){i={available:!1,power_w:null,reason:`error`,error:this._errorText(e),unavailable_axes:[],missing_corners:[],resolved:{}}}this._refreshing=!1,this.view===`edit`&&this.draft===e&&(JSON.stringify(t)===JSON.stringify(ui(e,this.cells))?(this.validation=r,this.preview=i):this._refreshQueued=!0,this._refreshQueued&&(this._refreshQueued=!1,this._refreshDraft()))}_rebuildGrid(e=!1){let t=this.draft;if(!t)return!1;let n=this.t,r=li(t.config);if(r.some(e=>e.levels.length===0))return this.cells={},!0;let i=ni(r);return i>da?(this.error=n(`measurements.grid_too_large`,{count:i,max:da}),!1):e&&i>ua&&!window.confirm(n(`measurements.confirm_large`,{count:i}))?!1:(this.cells=ri(r,this.cells),!0)}_activateDraft(e,t,n={}){this._stopTimers(),this.draft=e,this.cells=t||{},this.validation=null,this.preview=null,this.revisions=n.revisions||[],this.revisionView=null,this.generationHistory=n.generationHistory||[],this.proposals=n.proposals||[],this.trainingResult=null,this.trainBusy=!1,this.calibrationInfo=n.calibrationInfo||null,this.calibrationProposals=n.calibrationProposals||[],this.calibrationResult=null,this.calibrationBusy=!1,this.profileMeta=n.profileMeta||null,this.error=null,this.message=null,(e.type||`table`)===`table`&&this._rebuildGrid(!1),this.view=`edit`,this._startPreviewTimer(),this._refreshDraft()}_startNewProfile(e=`table`){this._activateDraft(ci(e),{})}_startEstimatorDraft(e,t,n){this._activateDraft(ta(e,t,n),{})}_startEdit(e,t,n,r,i){let{draft:a,cells:o}=di(e);this._activateDraft(a,o,{revisions:e.revisions||[],generationHistory:t,proposals:n,profileMeta:e,calibrationInfo:r,calibrationProposals:i})}_leaveEditor(){this._stopTimers(),this.view=`list`,this.draft=null,this.cells={},this.validation=null,this.preview=null,this.revisionView=null,this.error=null,this.message=null,this._loadAll(!1)}async _openProfile(e,t=null){try{let[n,r,i]=await Promise.all([this._ws({type:`energyaccountant/get_profile`,profile_id:e}),this._ws({type:`energyaccountant/list_proposals`,profile_id:e}).catch(()=>({proposals:[]})),this._ws({type:`energyaccountant/list_calibration_proposals`,profile_id:e}).catch(()=>({proposals:[]}))]);this._startEdit(n.profile,n.generation_history||[],r.proposals||[],n.calibration||null,i.proposals||[]),this.message=t,this.error=null}catch(e){this.error=this._errorText(e)}}async _toggleProfile(e,t){try{if(!(await this._ws({type:`energyaccountant/save_profile`,profile_id:e,enabled:t})).saved){this.error=this.t(`list.toggle_failed`);return}await this._loadAll(!1)}catch(e){this.error=this._errorText(e)}}async _deleteProfile(e,t){if(window.confirm(this.t(`list.delete_confirm`,{name:t})))try{await this._ws({type:`energyaccountant/delete_profile`,profile_id:e}),this.message=this.t(`list.deleted`),await this._loadAll(!1)}catch(e){this.error=this._errorText(e)}}async _saveDraft(){let e=this.draft;if(!e)return;let t=this.t;if(!e.name.trim()){this.error=t(`profile.name_required`);return}for(let e of Object.values(this.cells))if(e.text.trim()!==``&&(e.error||e.readings.length===0)){this.error=t(`profile.cell_invalid`,{coordinate:B(e.coordinate,this._axisLabels())});return}let n=ea(e,ui(e,this.cells));this.busy=!0;try{let e=await this._ws(n);if(this.busy=!1,!e.saved){this.validation={valid:!1,issues:e.issues||[]},this.error=t(`profile.save_blocked`);return}e.profile&&await this._openProfile(e.profile.id,t(`profile.saved`))}catch(e){this.busy=!1,this.error=this._errorText(e)}}async _resetEnergy(){let e=this.draft;if(e?.id&&window.confirm(this.t(`history.reset_confirm`)))try{await this._ws({type:`energyaccountant/reset_energy`,profile_id:e.id}),await this._openProfile(e.id,this.t(`history.reset_done`))}catch(e){this.error=this._errorText(e)}}async _viewRevision(e){let t=this.draft;if(t?.id)try{let n=await this._ws({type:`energyaccountant/get_revision`,profile_id:t.id,revision:e});this.revisionView=n.revision}catch(e){this.error=this._errorText(e)}}async _saveSettings(){let e=this.t;try{let t=await this._ws({type:`energyaccountant/save_settings`,reference_power_entity:(this.settings.reference_power_entity||``).trim()||null,reference_energy_entity:(this.settings.reference_energy_entity||``).trim()||null});this.settings={reference_power_entity:t.settings?.reference_power_entity||``,reference_energy_entity:t.settings?.reference_energy_entity||``},this.reference=t.reference||null,this.residual=t.residual||null,this.message=e(`reference.saved`),this.error=null}catch(e){this.error=this._errorText(e)}}async _runReconcile(){let e=this.t;if(!this.reconcileStart||!this.reconcileEnd){this.error=e(`reconcile.choose_period`);return}let t=K(this.reconcileStart),n=K(this.reconcileEnd);if(Number.isNaN(t.getTime())||Number.isNaN(n.getTime()))this.error=e(`reconcile.invalid_period`);else try{let e=await this._ws({type:`energyaccountant/reconcile_period`,start:t.toISOString(),end:n.toISOString()});this.reconcileReport=e,this.error=null}catch(e){this.error=this._errorText(e)}}async _refreshProposals(e){let t=await this._ws({type:`energyaccountant/list_proposals`,profile_id:e});this.proposals=t.proposals||[]}async _runTrainer(){let e=this.draft,t=this.t;if(!e?.id){this.error=t(`trainer.save_requires_saved`);return}if(!this.trainStart||!this.trainEnd){this.error=t(`trainer.period_invalid`);return}let n=K(this.trainStart),r=K(this.trainEnd);if(Number.isNaN(n.getTime())||Number.isNaN(r.getTime())){this.error=t(`trainer.range_invalid`);return}let i=Number(this.trainWindow||300);if(!Number.isFinite(i)||i<60||i>3600)this.error=t(`trainer.window_invalid`);else{this.trainBusy=!0;try{let t=await this._ws({type:`energyaccountant/train_profile`,profile_id:e.id,start:n.toISOString(),end:r.toISOString(),window_seconds:i});this.trainingResult=t,await this._refreshProposals(e.id),this.trainBusy=!1,this.error=null}catch(e){this.trainBusy=!1,this.error=this._errorText(e)}}}async _approveProposal(e){let t=this.draft;if(t?.id)try{await this._ws({type:`energyaccountant/approve_proposal`,proposal_id:e}),await this._openProfile(t.id,this.t(`trainer.approved_message`))}catch(e){this.error=this._errorText(e)}}async _rejectProposal(e){let t=this.draft;if(t?.id)try{await this._ws({type:`energyaccountant/reject_proposal`,proposal_id:e}),await this._refreshProposals(t.id),this.message=this.t(`trainer.rejected_message`),this.error=null}catch(e){this.error=this._errorText(e)}}async _refreshCalibrationProposals(e){let t=await this._ws({type:`energyaccountant/list_calibration_proposals`,profile_id:e});this.calibrationProposals=t.proposals||[]}async _runCalibration(){let e=this.draft,t=this.t;if(!e?.id)this.error=t(`calibration.requires_saved`);else{this.calibrationBusy=!0;try{let t=await this._ws({type:`energyaccountant/propose_calibration`,profile_id:e.id});this.calibrationResult=t,await this._refreshCalibrationProposals(e.id);let n=await this._ws({type:`energyaccountant/get_profile`,profile_id:e.id});this.calibrationInfo=n.calibration||null,this.calibrationBusy=!1,this.error=null}catch(e){this.calibrationBusy=!1,this.error=this._errorText(e)}}}async _approveCalibrationProposal(e){let t=this.draft;if(t?.id)try{await this._ws({type:`energyaccountant/approve_calibration_proposal`,proposal_id:e}),await this._openProfile(t.id,this.t(`calibration.approved_message`))}catch(e){this.error=this._errorText(e)}}async _rejectCalibrationProposal(e){let t=this.draft;if(t?.id)try{await this._ws({type:`energyaccountant/reject_calibration_proposal`,proposal_id:e}),await this._refreshCalibrationProposals(t.id),this.message=this.t(`calibration.rejected_message`),this.error=null}catch(e){this.error=this._errorText(e)}}_axisLabels(){let e={};for(let t of this.draft?.config.axes||[])e[t.id]=t.label||t.id;return e}_setName(e){this.draft&&(this.draft.name=this._inputValue(e))}_setOrg(e,t){this.draft&&(this.draft.organization[e]=this._inputValue(t))}_setEnabled(e){this.draft&&(this.draft.enabled=this._checked(e))}_inputValue(e){return e.currentTarget.value}_checked(e){return e.currentTarget.checked}_setAxisField(e,t,n){let r=this.draft?.config.axes[e];r&&(r[t]=this._inputValue(n),this._scheduleRefresh())}_setAxisKind(e,t){let n=this.draft?.config.axes[e];n&&(n.kind=this._inputValue(t),n.kind===`numeric`&&(n.levels=n.levels.map(e=>{let t=Number(e);return e.trim()!==``&&Number.isFinite(t)?String(t):`0`})),this._rebuildGrid(!0),this._scheduleRefresh())}_setLevelInput(e,t,n){let r=this.draft?.config.axes[e];r&&r.levels[t]!==void 0&&(r.levels[t]=this._inputValue(n))}_levelCommitted(e,t,n){this._setLevelInput(e,t,n),this._rebuildGrid(!0),this._scheduleRefresh()}_addLevel(e){let t=this.draft?.config.axes[e];t&&(t.levels.push(``),this.requestUpdate())}_removeLevel(e,t){let n=this.draft?.config.axes[e];n&&n.levels.splice(t,1),this._rebuildGrid(!0),this._scheduleRefresh()}_addAxis(){let e=this.draft;e&&(e.config.axes.length>=4?this.error=this.t(`axes.max_axes`):(e.config.axes=[...e.config.axes,oi(`categorical`)],this._rebuildGrid(!0),this._scheduleRefresh()))}_removeAxis(e){let t=this.draft;if(!t)return;t.config.axes=t.config.axes.filter((t,n)=>n!==e);let n=new Set(t.config.axes.map(e=>e.id));t.config.breakdown_axis_id&&!n.has(t.config.breakdown_axis_id)&&(t.config.breakdown_axis_id=null),this._rebuildGrid(!0),this._scheduleRefresh()}_setBreakdown(e){this.draft&&(this.draft.config.breakdown_axis_id=this._inputValue(e)||null,this._scheduleRefresh())}_setCellText(e,t){let n=this.cells[e];if(!n)return;let r=this._inputValue(t),i=ei(r);n.text=r,n.readings=i.readings,n.watts=i.watts,n.error=i.error,this.requestUpdate(),this._scheduleRefresh()}_setDraftConfigField(e,t){this.draft&&(e!==`provider`&&e!==`source_id`||!this.draft.id)&&(this.draft.config[e]=this._inputValue(t),this._scheduleRefresh())}_setMode(e){this.draft&&(this.draft.config.accounting_mode=this._inputValue(e),this.requestUpdate(),this._scheduleRefresh())}_setSettingsField(e,t){this.settings={...this.settings,[e]:this._inputValue(t)}}_setReconcileStart(e){this.reconcileStart=this._inputValue(e)}_setReconcileEnd(e){this.reconcileEnd=this._inputValue(e)}_setTrainStart(e){this.trainStart=this._inputValue(e)}_setTrainEnd(e){this.trainEnd=this._inputValue(e)}_setTrainWindow(e){this.trainWindow=this._inputValue(e)}render(){let e=this.t;return D`
      <div class="wrap">
        <header class="header">
          <div>
            <h1>${e(`panel.title`)}</h1>
            <div class="muted">${e(`panel.subtitle`)}</div>
          </div>
        </header>
        ${this._renderBanners(e)}
        ${this.view===`edit`?this._renderEditor(e):this._renderList(e)}
      </div>
    `}_renderBanners(e){return D`
      ${this.error?D`<div class="banner error" role="alert">
              <span>${this.error}</span>
              <button
                class="btn secondary small"
                @click=${()=>{this.error=null}}
              >
                ${e(`common.dismiss`)}
              </button>
            </div>`:k}
      ${this.message?D`<div class="banner success">${this.message}</div>`:k}
    `}_renderList(e){return D`
      <div class="row between toolbar">
        <div class="muted">${e(`panel.profiles_count`,{count:this.profiles.length})}</div>
        <div class="actions">
          <button class="btn" @click=${()=>this._startNewProfile(`table`)}>
            <ha-icon icon="mdi:table-plus"></ha-icon>${e(`panel.new_table`)}
          </button>
          <button class="btn secondary" @click=${()=>this._startNewProfile(`external_energy`)}>
            <ha-icon icon="mdi:transmission-tower"></ha-icon>${e(`panel.new_external`)}
          </button>
          <button class="btn secondary" @click=${()=>void this._refreshProviders()}>
            <ha-icon icon="mdi:refresh"></ha-icon>${e(`panel.refresh_providers`)}
          </button>
        </div>
      </div>
      ${this.loading?D`<div class="card empty-state">${e(`panel.loading`)}</div>`:D`
              ${this.profiles.length===0?D`<div class="card empty-state">${e(`list.no_profiles`)}</div>`:D`${R(this.profiles,e=>e.id,t=>this._renderProfileCard(t,e))}`}
              <div class="card">
                <div class="row between">
                  <h2>${e(`providers.title`)}</h2>
                  <button class="btn secondary small" @click=${()=>void this._refreshProviders()}>
                    <ha-icon icon="mdi:refresh"></ha-icon>${e(`panel.refresh_providers`)}
                  </button>
                </div>
                ${this._renderProviders(e)}
              </div>
              <div class="card">
                <h2>${e(`reference.title`)}</h2>
                <div class="form-grid">
                  <label class="field">
                    <span>${e(`reference.power`)}</span>
                    <input
                      class="input"
                      .value=${this.settings.reference_power_entity}
                      placeholder=${e(`reference.power_placeholder`)}
                      @input=${e=>this._setSettingsField(`reference_power_entity`,e)}
                    />
                  </label>
                  <label class="field">
                    <span>${e(`reference.energy`)}</span>
                    <input
                      class="input"
                      .value=${this.settings.reference_energy_entity}
                      placeholder=${e(`reference.energy_placeholder`)}
                      @input=${e=>this._setSettingsField(`reference_energy_entity`,e)}
                    />
                  </label>
                </div>
                <div class="row" style="margin-top: 12px">
                  <button class="btn secondary small" @click=${()=>void this._saveSettings()}>
                    <ha-icon icon="mdi:content-save"></ha-icon>${e(`reference.save`)}
                  </button>
                </div>
                <div style="margin-top: 12px">${this._renderResidual(e)}</div>
              </div>
              <div class="card">
                <h2>${e(`reconcile.title`)}</h2>
                <div class="form-grid">
                  <label class="field">
                    <span>${e(`reconcile.start`)}</span>
                    <input
                      class="input"
                      type="datetime-local"
                      .value=${this.reconcileStart}
                      @input=${e=>this._setReconcileStart(e)}
                    />
                  </label>
                  <label class="field">
                    <span>${e(`reconcile.end`)}</span>
                    <input
                      class="input"
                      type="datetime-local"
                      .value=${this.reconcileEnd}
                      @input=${e=>this._setReconcileEnd(e)}
                    />
                  </label>
                </div>
                <div class="row" style="margin-top: 12px">
                  <button class="btn secondary small" @click=${()=>void this._runReconcile()}>
                    <ha-icon icon="mdi:chart-timeline-variant"></ha-icon>${e(`reconcile.run`)}
                  </button>
                </div>
                <div style="margin-top: 12px">${this._renderReconciliation(e)}</div>
              </div>
            `}
    `}_renderProfileCard(e,t){let n=e.status||{power_w:null,available:!1,reason:null},r;r=e.enabled?n.available?H(n.power_w,2):t(`list.unavailable`,{reason:this._reasonLabel(n.reason,t)}):t(`list.disabled`);let i=`list.type.${e.type||`table`}`,a=e.ownership||{},o=t(`list.ownership_group`,{power:a.power||t(`common.none`),energy:a.energy||t(`common.none`)});return D`
      <div class="card profile-card">
        <div class="row between wrap">
          <div>
            <div class="profile-name">
              ${e.name}
              <span class="badge">${t(i)}</span>
            </div>
            <div class="muted">
              ${t(`list.revision`,{revision:e.revision,count:e.revision_count})}
              ${e.breakdown_axis_id?` - ${t(`list.breakdown_selected`)}`:``} -
              ${t(`list.ownership`,{ownership:o})}
            </div>
          </div>
          <div class="actions">
            <button class="btn secondary small" @click=${()=>void this._openProfile(e.id)}>
              <ha-icon icon="mdi:pencil"></ha-icon>${t(`list.edit`)}
            </button>
            <button
              class="btn secondary small"
              @click=${()=>void this._toggleProfile(e.id,!e.enabled)}
            >
              <ha-icon
                icon=${e.enabled?`mdi:toggle-switch`:`mdi:toggle-switch-off`}
              ></ha-icon>
              ${e.enabled?t(`list.disable`):t(`list.enable`)}
            </button>
            <button
              class="btn danger small"
              @click=${()=>void this._deleteProfile(e.id,e.name)}
            >
              <ha-icon icon="mdi:delete"></ha-icon>${t(`list.delete`)}
            </button>
          </div>
        </div>
        <div class="stats">
          <div>
            <span class="stat-label">${t(`list.power`)}</span>
            <span class="stat-value ${n.available?`ok`:`warn`}">${r}</span>
          </div>
          <div>
            <span class="stat-label">${t(`list.energy`)}</span>
            <span class="stat-value">${U(e.energy_kwh,3)}</span>
          </div>
          <div>
            <span class="stat-label">${t(`list.generation`)}</span>
            <span class="stat-value">${e.generation??`-`}</span>
          </div>
        </div>
      </div>
    `}_renderProviders(e){return this.providers.length===0?D`<div class="empty-state">${e(`providers.none`)}</div>`:D`${R(this.providers,e=>e.domain,t=>this._renderProvider(t,e))}`}_renderProvider(e,t){let n=e.available,r=n?t(`providers.available`):t(`providers.unavailable`,{reason:this._reasonLabel(e.reason,t)}),i=e=>{let t=this.profiles.find(t=>t.id===e);return t?t.name:String(e||``)};return D`
      <div class="provider-card">
        <div class="row between wrap">
          <div class="row">
            <strong>${e.domain}</strong>
            <span class="badge ${n?`ok`:`bad`}">${r}</span>
          </div>
          <span class="muted">
            ${t(`providers.contract`,{contract:e.contract_version??`?`,model:e.model_version??`?`,supported:e.supported_contract_version??`?`})}
          </span>
        </div>
        ${e.error?D`<div class="err">${e.error}</div>`:k}
        <div class="muted small-text">
          ${t(`providers.sources`,{count:e.sources?.length||0,reloads:e.reload_count??0})}
        </div>
        ${(e.sources||[]).length===0?D`<div class="empty-state small-text">${t(`providers.no_sources`)}</div>`:D`${(e.sources||[]).map(n=>this._renderSource(e,n,i,t))}`}
      </div>
    `}_renderSource(e,t,n,r){let i=t.available?H(t.power_w,1):r(`providers.no_estimate`,{reason:this._reasonLabel(t.reason,r)}),a=t.missing_inputs?.length?` - ${r(`providers.missing`,{missing:t.missing_inputs.join(`, `)})}`:``,o=t.configured_profile_id?D`<span class="badge"
          >${r(`providers.profile_badge`,{name:n(t.configured_profile_id)})}</span
        >`:D`<button
          class="btn secondary small"
          @click=${()=>this._startEstimatorDraft(e.domain,t.source_id,t.label||t.source_id)}
        >
          <ha-icon icon="mdi:plus"></ha-icon>${r(`providers.add_estimator`)}
        </button>`;return D`
      <div class="row between source-row">
        <div>
          <strong>${t.label||t.source_id}</strong>
          <span class="muted">
            ${r(`providers.source_kind`,{kind:t.kind||`source`,source_id:t.source_id})}
          </span>
          <div class="muted">
            ${i}${t.mode?` - ${r(`providers.mode`,{mode:t.mode})}`:``}${a}
          </div>
        </div>
        <div>${o}</div>
      </div>
    `}_renderResidual(e){let t=this.residual;if(!t)return D`<div class="empty-state">${e(`reference.loading`)}</div>`;if(t.status===`not_configured`)return D`<div class="empty-state">${e(`reference.not_configured`)}</div>`;let n=`status.${t.status}`;return D`
      <div class="row">
        <span class="badge ${t.status===`complete`?`ok`:t.status===`reference_unavailable`?`bad`:`warn`}">${e(n)}</span>
      </div>
      <div class="stats">
        <div>
          <span class="stat-label">${e(`reference.label_power`)}</span>
          <span class="stat-value">${H(t.reference_power_w,2)}</span>
        </div>
        <div>
          <span class="stat-label">${e(`reference.label_modeled`)}</span>
          <span class="stat-value">${H(t.modeled_power_w,2)}</span>
        </div>
        <div>
          <span class="stat-label">${e(`reference.label_residual`)}</span>
          <span class="stat-value">${H(t.residual_power_w,2)}</span>
        </div>
      </div>
      ${t.reference_reason?D`<div class="muted">
              ${e(`reference.title`)}: ${this._reasonLabel(t.reference_reason,e)}
            </div>`:k}
      ${t.missing_profiles&&t.missing_profiles.length>0?D`<div class="muted" style="margin-top: 8px">${e(`reference.incomplete`)}</div>
              <ul class="issue-list">
                ${t.missing_profiles.map(t=>D`<li>${t.name}: ${this._reasonLabel(t.reason,e)}</li>`)}
              </ul>`:k}
      <div class="muted small-text">${e(`reference.observe_hint`)}</div>
    `}_renderReconciliation(e){let t=this.reconcileReport;if(!t)return D`<div class="empty-state">${e(`reconcile.hint`)}</div>`;let n=[];for(let e of[t.reference,...t.profiles||[]])for(let t of e.gaps||[])n.push(`${e.name}: ${W(t.start)} - ${W(t.end)}`);return D`
      <div class="row">
        <span class="badge ${t.complete?`ok`:`warn`}">
          ${t.complete?e(`reconcile.complete`):e(`reconcile.incomplete`)}
        </span>
        <span class="muted">
          ${e(`reconcile.buckets`,{start:W(t.period_start),end:W(t.period_end),count:t.bucket_count})}
        </span>
      </div>
      <div class="stats">
        <div>
          <span class="stat-label">${e(`reconcile.label_reference`)}</span>
          <span class="stat-value">
            ${U(t.reference.total_kwh,3)}
            (${ra(t.reference.coverage_ratio)})
          </span>
        </div>
        <div>
          <span class="stat-label">${e(`reconcile.label_modeled`)}</span>
          <span class="stat-value">${U(t.modeled_total_kwh,3)}</span>
        </div>
        <div>
          <span class="stat-label">${e(`reconcile.label_residual`)}</span>
          <span class="stat-value">${U(t.residual_kwh,3)}</span>
        </div>
      </div>
      <div class="table-wrap">
        <table class="grid-table">
          <thead>
            <tr>
              <th>${e(`reconcile.profile`)}</th>
              <th>${e(`reconcile.entity`)}</th>
              <th>${e(`reconcile.energy`)}</th>
              <th>${e(`reconcile.coverage`)}</th>
              <th>${e(`reconcile.share`)}</th>
              <th>${e(`reconcile.gaps`)}</th>
              <th>${e(`reconcile.stats`)}</th>
            </tr>
          </thead>
          <tbody>
            ${(t.profiles||[]).length===0?D`<tr>
                    <td colspan="7" class="muted">${e(`reconcile.no_profiles`)}</td>
                  </tr>`:R(t.profiles||[],e=>e.profile_id||e.name,t=>D`
                      <tr>
                        <td>${t.name}</td>
                        <td>${t.entity_id||`-`}</td>
                        <td>${U(t.total_kwh,3)}</td>
                        <td>${ra(t.coverage_ratio)}</td>
                        <td>${ra(t.share_of_reference)}</td>
                        <td>${(t.gaps||[]).length}</td>
                        <td>
                          ${t.missing_statistics?D`<span class="badge warn">${e(`reconcile.missing`)}</span>`:D`<span class="badge ok">${e(`reconcile.ok`)}</span>`}
                        </td>
                      </tr>
                    `)}
          </tbody>
        </table>
      </div>
      ${t.missing_statistics&&t.missing_statistics.length>0?D`<div class="muted small-text">${e(`reconcile.missing_stats`)}</div>
              <ul class="issue-list">
                ${t.missing_statistics.map(e=>D`<li>${e.kind} ${e.name} (${e.entity_id||`-`})</li>`)}
              </ul>`:k}
      ${n.length>0?D`<div class="muted small-text">${e(`reconcile.gaps_title`)}</div>
              <ul class="issue-list">
                ${n.slice(0,50).map(e=>D`<li>${e}</li>`)}
              </ul>
              ${n.length>50?D`<div class="muted">
                      ${e(`reconcile.showing_gaps`,{shown:50,total:n.length})}
                    </div>`:k}`:k}
    `}_renderEditor(e){let t=this.draft;if(!t)return k;let n=t.type||`table`,r=`list.type.${n}`,i=D`
      <div class="row between toolbar">
        <button class="btn secondary" @click=${()=>this._leaveEditor()}>
          <ha-icon icon="mdi:arrow-left"></ha-icon>${e(`common.back`)}
        </button>
        <div class="actions">
          <button class="btn secondary" @click=${()=>void this._refreshDraft()}>
            <ha-icon icon="mdi:check-decagram"></ha-icon>${e(`common.validate`)}
          </button>
          ${n===`table`?D`<button class="btn secondary" @click=${()=>void this._refreshDraft()}>
                  <ha-icon icon="mdi:eye"></ha-icon>${e(`common.refresh_preview`)}
                </button>`:k}
          <button class="btn" ?disabled=${this.busy} @click=${()=>void this._saveDraft()}>
            <ha-icon icon="mdi:content-save"></ha-icon>
            ${this.busy?e(`common.saving`):e(`common.save`)}
          </button>
        </div>
      </div>
    `,a=D`
      <div class="card">
        <h2>${e(`profile.section`)} <span class="badge">${e(r)}</span></h2>
        <div class="form-grid">
          <label class="field">
            <span>${e(`profile.name`)}</span>
            <input
              class="input"
              .value=${t.name}
              placeholder=${e(`profile.name_placeholder`)}
              @input=${e=>this._setName(e)}
            />
          </label>
          <label class="field checkbox-field">
            <span>${e(`profile.enabled`)}</span>
            <input
              type="checkbox"
              .checked=${t.enabled}
              @change=${e=>this._setEnabled(e)}
            />
          </label>
          <label class="field">
            <span>${e(`profile.area`)}</span>
            <input
              class="input"
              .value=${t.organization.area_id}
              placeholder=${e(`profile.area_placeholder`)}
              @input=${e=>this._setOrg(`area_id`,e)}
            />
          </label>
          <label class="field">
            <span>${e(`profile.target`)}</span>
            <input
              class="input"
              .value=${t.organization.target_entity}
              placeholder=${e(`profile.target_placeholder`)}
              @input=${e=>this._setOrg(`target_entity`,e)}
            />
          </label>
        </div>
        <div class="muted small-text">${e(`profile.metadata_note`)}</div>
      </div>
    `;return n===`external_energy`?D`
        ${i}${a}${this._renderExternalEditor(e)}${this._validationCard(e)}
        ${this._renderHistory(e)}
      `:n===`estimator`?D`
        ${i}${a}${this._renderEstimatorEditor(e)}${this._validationCard(e)}
        ${this._renderHistory(e)}
      `:D`
      ${i}${a}
      <div class="card">
        <div class="row between">
          <h2>${e(`axes.title`)}</h2>
          <button class="btn secondary small" @click=${()=>this._addAxis()}>
            <ha-icon icon="mdi:plus"></ha-icon>${e(`axes.add`)}
          </button>
        </div>
        ${t.config.axes.length===0?D`<div class="empty-state">${e(`axes.empty`)}</div>`:D`<div class="axes-stack">
                ${t.config.axes.map((t,n)=>this._renderAxis(t,n,e))}
              </div>`}
      </div>
      ${this._renderBreakdown(t,e)}
      <div class="card">
        <div class="row between">
          <h2>${e(`measurements.title`)}</h2>
          <button class="btn secondary small" @click=${()=>this._rebuildGridHandler()}>
            <ha-icon icon="mdi:grid"></ha-icon>${e(`measurements.rebuild`)}
          </button>
        </div>
        <div class="muted small-text">${e(`measurements.hint`)}</div>
        ${this._renderGrid(e)}
      </div>
      ${this._validationCard(e)}
      <div class="card">
        <h2>${e(`plan.title`)}</h2>
        ${this._renderPlan(e)}
      </div>
      <div class="card">
        <h2>${e(`preview.title`)}</h2>
        ${this._renderPreview(e)}
      </div>
      ${this._renderTrainer(e)}${this._renderHistory(e)}
    `}_rebuildGridHandler(){this._rebuildGrid(!0)&&this._scheduleRefresh(),this.requestUpdate()}_validationCard(e){return D`
      <div class="card">
        <h2>${e(`validation.title`)}</h2>
        ${this._renderValidation(e)}
      </div>
    `}_renderAxis(e,t,n){return D`
      <div class="axis-card">
        <div class="row between">
          <strong>${n(`axes.axis_index`,{index:t+1})}</strong>
          <button class="btn danger small" @click=${()=>this._removeAxis(t)}>
            <ha-icon icon="mdi:delete"></ha-icon>${n(`axes.remove`)}
          </button>
        </div>
        <div class="form-grid" style="margin-top: 12px">
          <label class="field">
            <span>${n(`axes.label`)}</span>
            <input
              class="input"
              .value=${e.label}
              placeholder=${n(`axes.label_placeholder`)}
              @input=${e=>this._setAxisField(t,`label`,e)}
            />
          </label>
          <label class="field">
            <span>${n(`axes.kind`)}</span>
            <select class="input" @change=${e=>this._setAxisKind(t,e)}>
              <option value="categorical" ?selected=${e.kind===`categorical`}>
                ${n(`axes.kind_categorical`)}
              </option>
              <option value="numeric" ?selected=${e.kind===`numeric`}>
                ${n(`axes.kind_numeric`)}
              </option>
            </select>
          </label>
          <label class="field">
            <span>${n(`axes.source`)}</span>
            <input
              class="input"
              .value=${e.source_entity}
              placeholder=${n(`axes.source_placeholder`)}
              @input=${e=>this._setAxisField(t,`source_entity`,e)}
            />
          </label>
          <label class="field">
            <span>${n(`axes.attribute`)}</span>
            <input
              class="input"
              .value=${e.attribute}
              placeholder=${n(`axes.attribute_placeholder`)}
              @input=${e=>this._setAxisField(t,`attribute`,e)}
            />
          </label>
          <label class="field">
            <span>${n(`axes.unit`)}</span>
            <input
              class="input"
              .value=${e.unit}
              placeholder=${n(`axes.unit_placeholder`)}
              @input=${e=>this._setAxisField(t,`unit`,e)}
            />
          </label>
        </div>
        ${this._renderLiveValue(e,n)}
        <div class="levels">
          <div class="row between">
            <span class="muted">
              ${e.kind===`numeric`?n(`axes.levels_numeric`):n(`axes.levels_categorical`)}
            </span>
            <button class="btn secondary small" @click=${()=>this._addLevel(t)}>
              <ha-icon icon="mdi:plus"></ha-icon>${n(`axes.add_level`)}
            </button>
          </div>
          ${e.levels.length===0?D`<div class="muted">${n(`axes.no_levels`)}</div>`:R(e.levels,(t,n)=>`${e.id}:${n}`,(r,i)=>D`
                    <div class="level-row">
                      <input
                        class="input"
                        .value=${r}
                        inputmode=${e.kind===`numeric`?`decimal`:`text`}
                        @input=${e=>this._setLevelInput(t,i,e)}
                        @change=${e=>this._levelCommitted(t,i,e)}
                      />
                      <button
                        class="btn secondary small"
                        @click=${()=>this._removeLevel(t,i)}
                      >
                        ${n(`common.remove`)}
                      </button>
                    </div>
                  `)}
        </div>
      </div>
    `}_renderLiveValue(e,t){let n=(e.source_entity||``).trim();if(!n)return D`<div class="muted small-text" style="margin-top: 8px">
        ${t(`axes.live_choose`)}
      </div>`;let r=this._hass?.states?.[n];if(!r)return D`<div class="muted small-text" style="margin-top: 8px">
        ${t(`axes.live_missing`)}
      </div>`;let i=(e.attribute||``).trim(),a=i?r.attributes?.[i]:r.state;return D`<div class="muted small-text" style="margin-top: 8px">
      ${t(`axes.live_current`,{value:a===void 0?t(`axes.live_attribute_missing`):String(a)})}
    </div>`}_renderBreakdown(e,t){let n=e.config.axes.filter(e=>e.kind===`categorical`);return D`
      <div class="card">
        <h2>${t(`breakdown.title`)}</h2>
        <div class="form-grid">
          <label class="field">
            <span>${t(`breakdown.axis`)}</span>
            <select class="input" @change=${e=>this._setBreakdown(e)}>
              <option value="" ?selected=${!e.config.breakdown_axis_id}>
                ${t(`breakdown.none`)}
              </option>
              ${n.map(t=>D`
                  <option value=${t.id} ?selected=${e.config.breakdown_axis_id===t.id}>
                    ${t.label||t.id}
                  </option>
                `)}
            </select>
          </label>
        </div>
        <div class="muted small-text">${t(`breakdown.hint`)}</div>
      </div>
    `}_renderGrid(e){let t=Object.values(this.cells);if(t.length===0)return D`<div class="empty-state">${e(`measurements.no_cells`)}</div>`;let n=this._axisLabels();return D`
      <div class="table-wrap">
        <table class="grid-table">
          <thead>
            <tr>
              <th>${e(`measurements.coordinate`)}</th>
              <th>${e(`measurements.readings`)}</th>
              <th>${e(`measurements.average`)}</th>
            </tr>
          </thead>
          <tbody>
            ${R(t,e=>z(e.coordinate),t=>{let r=z(t.coordinate);return D`
                  <tr>
                    <td>${B(t.coordinate,n)}</td>
                    <td>
                      <input
                        class="input readings-input"
                        .value=${t.text}
                        placeholder=${e(`measurements.placeholder`)}
                        @input=${e=>this._setCellText(r,e)}
                      />
                    </td>
                    <td class="watts-cell ${t.error?`err`:``}">
                      ${t.error?e(`measurements.invalid`):t.watts===null?``:H(t.watts,2)}
                    </td>
                  </tr>
                `})}
          </tbody>
        </table>
      </div>
    `}_renderValidation(e){let t=this.validation;if(!t)return D`<div class="empty-state">${e(`validation.waiting`)}</div>`;let n=t.issues||[],r=n.filter(e=>e.severity===`error`),i=n.filter(e=>e.severity===`warning`&&e.code!==`missing_corner`);return D`
      <div class="row">
        ${t.valid?D`<span class="badge ok">${e(`validation.valid`)}</span>`:D`<span class="badge bad">${e(`validation.invalid`)}</span>`}
        ${t.grid_size===void 0?k:D`<span class="muted"
                >${e(`validation.grid_size`,{count:t.grid_size})}</span
              >`}
      </div>
      ${n.length===0?D`<div class="ok small-text">${e(`validation.no_issues`)}</div>`:k}
      ${r.length>0?D`<ul class="issue-list">
              ${r.map(e=>D`<li class="err">${e.message}</li>`)}
            </ul>`:k}
      ${i.length>0?D`<ul class="issue-list">
              ${i.map(e=>D`<li class="warn">${e.message}</li>`)}
            </ul>`:k}
    `}_renderPlan(e){let t=this.validation;if(!t)return D`<div class="empty-state">${e(`plan.waiting`)}</div>`;let n=t.measurement_plan;if(!n)return D`<div class="empty-state">${e(`plan.fix_errors`)}</div>`;let r=n.filter(e=>e.measured).length,i=n.filter(e=>!e.measured);if(i.length===0)return D`
        <div class="muted">${e(`plan.summary`,{measured:r,total:n.length,missing:0})}</div>
        <div class="ok small-text">${e(`plan.all_measured`)}</div>
      `;let a=this.draft?.config.axes||[],o={};for(let e of a)o[e.id]=e;return D`
      <div class="muted">
        ${e(`plan.summary`,{measured:r,total:n.length,missing:i.length})}
      </div>
      <ul class="plan-list">
        ${i.slice(0,200).map(t=>D`<li>
              <strong>${B(t.coordinate,this._axisLabels())}</strong>
              <br />
              <span class="muted">${(t=>Object.entries(t).map(([t,n])=>{let r=o[t],i=r?`${r.source_entity||`?`}${r.attribute?`.${r.attribute}`:``}`:`?`;return e(`plan.step`,{label:r?.label||t,target:i,level:String(n)})}).join(`; `))(t.coordinate)}</span>
            </li>`)}
      </ul>
      ${i.length>200?D`<div class="muted">
              ${e(`plan.showing_first`,{shown:200,total:i.length})}
            </div>`:k}
    `}_renderPreview(e){let t=this.preview;return t?t.reason===`error`?D`<div class="err">
        ${e(`preview.failed`,{error:t.error||e(`common.unknown`)})}
      </div>`:t.available?D`
        <div class="power-value">${H(t.power_w,2)}</div>
        ${Object.keys(t.resolved||{}).length>0?D`
                <table class="kv-table">
                  <tbody>
                    ${Object.entries(t.resolved||{}).map(([e,t])=>D`
                        <tr>
                          <th>${this._axisLabels()[e]||e}</th>
                          <td>${String(t)}</td>
                        </tr>
                      `)}
                  </tbody>
                </table>
              `:k}
      `:t.reason===`not_applicable`?D`<div class="empty-state">${e(`preview.not_applicable`)}</div>`:D`
      <div class="row">
        <span class="badge warn">${this._reasonLabel(t.reason,e)}</span>
      </div>
      ${t.unavailable_axes&&t.unavailable_axes.length>0?D`<ul class="issue-list">
              ${t.unavailable_axes.map(t=>D`<li>
                    ${t.label||t.axis_id}: ${this._reasonLabel(t.reason,e)}
                  </li>`)}
            </ul>`:k}
      ${t.missing_corners&&t.missing_corners.length>0?D`<div class="muted">${e(`preview.missing_corners`)}</div>
              <ul class="issue-list">
                ${t.missing_corners.map(e=>D`<li>${B(e,this._axisLabels())}</li>`)}
              </ul>`:k}
      ${t.issues&&t.issues.length>0?D`<ul class="issue-list">
              ${t.issues.filter(e=>e.code!==`missing_corner`).map(e=>D`<li class="warn">${e.message}</li>`)}
            </ul>`:k}
    `:D`<div class="empty-state">${e(`preview.waiting`)}</div>`}_renderExternalEditor(e){let t=this.draft?.config;if(!t)return D``;let n=t.accounting_mode||`read_only`;return D`
      <div class="card">
        <h2>${e(`external.title`)}</h2>
        <div class="form-grid">
          <label class="field">
            <span>${e(`external.power_entity`)}</span>
            <input
              class="input"
              .value=${t.power_entity}
              placeholder=${e(`external.power_placeholder`)}
              @input=${e=>this._setDraftConfigField(`power_entity`,e)}
            />
          </label>
          <label class="field">
            <span>${e(`external.energy_entity`)}</span>
            <input
              class="input"
              .value=${t.energy_entity}
              placeholder=${e(`external.energy_placeholder`)}
              @input=${e=>this._setDraftConfigField(`energy_entity`,e)}
            />
          </label>
          <label class="field">
            <span>${e(`external.mode`)}</span>
            <select class="input" @change=${e=>this._setMode(e)}>
              <option value="read_only" ?selected=${n===`read_only`}>
                ${e(`external.mode_read_only`)}
              </option>
              <option value="own_energy" ?selected=${n===`own_energy`}>
                ${e(`external.mode_own_energy`)}
              </option>
            </select>
          </label>
          <label class="field">
            <span>${e(`external.power_unit`)}</span>
            <input
              class="input"
              .value=${t.power_unit}
              placeholder=${e(`external.power_unit_placeholder`)}
              @input=${e=>this._setDraftConfigField(`power_unit`,e)}
            />
          </label>
          <label class="field">
            <span>${e(`external.energy_unit`)}</span>
            <input
              class="input"
              .value=${t.energy_unit}
              placeholder=${e(`external.energy_unit_placeholder`)}
              @input=${e=>this._setDraftConfigField(`energy_unit`,e)}
            />
          </label>
        </div>
        <div class="muted small-text">
          ${e(n===`own_energy`?`external.hint_own_energy`:`external.hint_read_only`)}
        </div>
      </div>
    `}_renderEstimatorEditor(e){let t=this.draft?.config;if(!t)return D``;let n=!!this.draft?.id;return D`
      <div class="card">
        <h2>${e(`estimator.title`)}</h2>
        <div class="form-grid">
          <label class="field">
            <span>${e(`estimator.provider`)}</span>
            <input
              class="input"
              .value=${t.provider}
              placeholder=${e(`estimator.provider_placeholder`)}
              ?disabled=${n}
              @input=${e=>this._setDraftConfigField(`provider`,e)}
            />
          </label>
          <label class="field">
            <span>${e(`estimator.source_id`)}</span>
            <input
              class="input"
              .value=${t.source_id}
              placeholder=${e(`estimator.source_placeholder`)}
              ?disabled=${n}
              @input=${e=>this._setDraftConfigField(`source_id`,e)}
            />
          </label>
        </div>
        <div class="muted small-text">${e(`estimator.hint`)}</div>
      </div>
      ${this._renderCalibrationCard(e)}
    `}_renderDiagnosticList(e){return e.length===0?k:D`<ul class="issue-list">
          ${e.map(e=>D`<li>${e}</li>`)}
        </ul>`}_renderIssues(e,t){return!e||e.length===0?k:D`
      <ul class="issue-list">
        ${e.map(e=>D`<li class=${e.severity===`error`?`err`:`warn`}>
              ${e.message} <span class="muted">(${e.code||t(`providers.unknown`)})</span>
            </li>`)}
      </ul>
    `}_renderTrainer(e){let t=this.trainingResult,n=this.draft;return D`
      <div class="card">
        <h2>${e(`trainer.title`)}</h2>
        <div class="muted small-text">${e(`trainer.hint`)}</div>
        <div class="form-grid" style="margin-top: 8px">
          <label class="field">
            <span>${e(`trainer.start`)}</span>
            <input
              class="input"
              type="datetime-local"
              .value=${this.trainStart}
              @input=${e=>this._setTrainStart(e)}
            />
          </label>
          <label class="field">
            <span>${e(`trainer.end`)}</span>
            <input
              class="input"
              type="datetime-local"
              .value=${this.trainEnd}
              @input=${e=>this._setTrainEnd(e)}
            />
          </label>
          <label class="field">
            <span>${e(`trainer.window`)}</span>
            <input
              class="input"
              type="number"
              min="60"
              max="3600"
              .value=${String(this.trainWindow)}
              @input=${e=>this._setTrainWindow(e)}
            />
          </label>
        </div>
        <div class="row" style="margin-top: 8px">
          <button
            class="btn secondary small"
            ?disabled=${this.trainBusy||!n?.id}
            @click=${()=>void this._runTrainer()}
          >
            <ha-icon icon="mdi:tune"></ha-icon>
            ${this.trainBusy?e(`trainer.running`):e(`trainer.run`)}
          </button>
        </div>
        ${t?D`
                <div class="provider-card">
                  <div class="row">
                    <span class="badge ${t.status===`proposed`?`ok`:`bad`}">
                      ${t.status===`proposed`?e(`trainer.proposal_created`):e(`trainer.rejected`)}
                    </span>
                  </div>
                  ${this._renderIssues(t.issues||[],e)}
                  ${this._renderDiagnosticList(ca(t.diagnostics||{},e))}
                </div>
              `:k}
        <h3>${e(`trainer.proposals`)}</h3>
        ${this.proposals.length===0?D`<div class="empty-state">${e(`trainer.no_proposals`)}</div>`:D`${R(this.proposals,e=>e.id,t=>this._renderTrainerProposal(t,e))}`}
      </div>
    `}_renderTrainerProposal(e,t){let n=e.status===`approved`?`ok`:e.status===`rejected`?`bad`:`warn`,r=e.approved_revision?t(`trainer.approved_revision`,{base:e.base_revision,approved:e.approved_revision}):t(`trainer.base_revision`,{revision:e.base_revision});return D`
      <div class="provider-card">
        <div class="row between wrap">
          <div class="row">
            <strong>${t(`status.${e.status}`)}</strong>
            <span class="badge ${n}">${r}</span>
          </div>
          <span class="muted">${W(e.created_at)}</span>
        </div>
        <div class="muted small-text">
          ${t(`trainer.cells_background`,{cells:e.proposed_cell_count??0,background:e.background_w===null||e.background_w===void 0?`-`:H(e.background_w,2),start:W(e.period_start),end:W(e.period_end),window:e.window_seconds??`-`})}
        </div>
        ${this._renderIssues(e.issues||[],t)}
        <details>
          <summary>${t(`trainer.diagnostics`)}</summary>
          ${this._renderDiagnosticList(ca(e.diagnostics||{},t))}
        </details>
        ${e.status===`proposed`?D`<div class="actions" style="margin-top: 8px">
                <button class="btn small" @click=${()=>void this._approveProposal(e.id)}>
                  <ha-icon icon="mdi:check"></ha-icon>${t(`trainer.approve`)}
                </button>
                <button
                  class="btn danger small"
                  @click=${()=>void this._rejectProposal(e.id)}
                >
                  <ha-icon icon="mdi:close"></ha-icon>${t(`trainer.reject`)}
                </button>
              </div>`:k}
      </div>
    `}_renderCalibrationCard(e){let t=this.calibrationInfo,n=this.calibrationResult,r=!!this.draft?.id,i=t?.schema_parameters?Object.entries(t.schema_parameters).map(([e,t])=>D`
            <tr>
              <td>${e}</td>
              <td>${String(t.default??`-`)}</td>
              <td>${String(t.min??`-`)}</td>
              <td>${String(t.max??`-`)}</td>
              <td>${String(t.shrinkage??`-`)}</td>
              <td>${String(t.description??``)}</td>
            </tr>
          `):[];return D`
      <div class="card">
        <h2>${e(`calibration.title`)}</h2>
        <div class="muted small-text">${e(`calibration.hint`)}</div>
        ${t?D`
                <div class="muted small-text" style="margin-top: 8px">
                  ${e(`calibration.info`,{provider:t.provider,source_id:t.source_id,generation:t.generation})}
                  ${t.accepted_parameters?e(`calibration.accepted`,{parameters:q(t.accepted_parameters),applied_at:W(t.applied_at)}):e(`calibration.defaults`)}
                  ${e(`calibration.evidence`,{usable:t.evidence_usable_count??0,total:t.evidence_count??0,pending:t.pending_proposals??0})}
                  ${t.provider_available?``:e(`calibration.unavailable`,{reason:this._reasonLabel(t.provider_reason,e)})}
                </div>
                ${i.length>0?D`<div class="table-wrap">
                        <table class="grid-table">
                          <thead>
                            <tr>
                              <th>${e(`calibration.parameter`)}</th>
                              <th>${e(`calibration.default`)}</th>
                              <th>${e(`calibration.min`)}</th>
                              <th>${e(`calibration.max`)}</th>
                              <th>${e(`calibration.shrinkage`)}</th>
                              <th>${e(`calibration.description`)}</th>
                            </tr>
                          </thead>
                          <tbody>
                            ${i}
                          </tbody>
                        </table>
                      </div>`:k}
              `:D`<div class="empty-state small-text">${e(`calibration.no_info`)}</div>`}
        <div class="row" style="margin-top: 8px">
          <button
            class="btn secondary small"
            ?disabled=${this.calibrationBusy||!r}
            @click=${()=>void this._runCalibration()}
          >
            <ha-icon icon="mdi:scale-balance"></ha-icon>
            ${this.calibrationBusy?e(`calibration.evaluating`):e(`calibration.propose`)}
          </button>
        </div>
        ${n?D`
                <div class="provider-card">
                  <div class="row">
                    <span class="badge ${n.status===`proposed`?`ok`:`bad`}">
                      ${n.status===`proposed`?e(`calibration.proposal_created`):e(`calibration.proposal_rejected`)}
                    </span>
                  </div>
                  ${this._renderIssues(n.issues||[],e)}
                  ${this._renderDiagnosticList(la(n.diagnostics||{},e))}
                </div>
              `:k}
        <h3>${e(`calibration.proposals`)}</h3>
        ${this.calibrationProposals.length===0?D`<div class="empty-state">${e(`calibration.no_proposals`)}</div>`:D`${R(this.calibrationProposals,e=>e.id,t=>this._renderCalibrationProposal(t,e))}`}
      </div>
    `}_renderCalibrationProposal(e,t){let n=e.status===`approved`?`ok`:e.status===`rejected`?`bad`:`warn`,r=e.approved_generation?t(`calibration.generation_approved`,{base:e.base_generation,approved:e.approved_generation}):t(`calibration.generation_badge`,{base:e.base_generation});return D`
      <div class="provider-card">
        <div class="row between wrap">
          <div class="row">
            <strong>${t(`status.${e.status}`)}</strong>
            <span class="badge ${n}">${r}</span>
          </div>
          <span class="muted">${W(e.created_at)}</span>
        </div>
        <div class="muted small-text">
          ${t(`calibration.current_proposed`,{current:q(e.current_parameters||{}),proposed:q(e.proposed_parameters||{})})}
        </div>
        ${this._renderIssues(e.issues||[],t)}
        <details>
          <summary>${t(`calibration.conditions`)}</summary>
          ${this._renderDiagnosticList(la(e.diagnostics||{},t))}
        </details>
        ${e.status===`proposed`?D`<div class="actions" style="margin-top: 8px">
                <button
                  class="btn small"
                  @click=${()=>void this._approveCalibrationProposal(e.id)}
                >
                  <ha-icon icon="mdi:check"></ha-icon>${t(`calibration.approve`)}
                </button>
                <button
                  class="btn danger small"
                  @click=${()=>void this._rejectCalibrationProposal(e.id)}
                >
                  <ha-icon icon="mdi:close"></ha-icon>${t(`calibration.reject`)}
                </button>
              </div>`:k}
      </div>
    `}_renderHistory(e){if(!this.draft?.id)return k;let t=(this.profileMeta?.ownership||{}).energy===`owned`;return D`
      <div class="card">
        <div class="row between wrap">
          <h2>${e(`history.title`)}</h2>
          ${t?D`<button class="btn danger small" @click=${()=>void this._resetEnergy()}>
                  <ha-icon icon="mdi:restore"></ha-icon>${e(`history.reset`)}
                </button>`:D`<span class="muted small-text">${e(`history.external_readonly`)}</span>`}
        </div>
        ${this.revisions.length===0?D`<div class="empty-state">${e(`history.no_revisions`)}</div>`:D`<ul class="plain-list">
                ${this.revisions.map(t=>D`
                    <li class="row between wrap">
                      <span>
                        ${e(`history.revision_line`,{revision:t.revision,effective:W(t.effective_from)})}
                      </span>
                      <button
                        class="btn secondary small"
                        @click=${()=>void this._viewRevision(t.revision)}
                      >
                        ${e(`common.view_snapshot`)}
                      </button>
                    </li>
                  `)}
              </ul>`}
        ${this.revisionView?D`<div class="snapshot">
                <div class="row between">
                  <strong>
                    ${e(`history.snapshot`,{revision:this.revisionView.revision})}
                  </strong>
                  <button
                    class="btn secondary small"
                    @click=${()=>{this.revisionView=null}}
                  >
                    ${e(`common.close`)}
                  </button>
                </div>
                <pre>${JSON.stringify(this.revisionView,null,2)}</pre>
              </div>`:k}
        <h3>${e(`history.generations`)}</h3>
        ${this.generationHistory.length===0?D`<div class="empty-state">${e(`history.no_generations`)}</div>`:D`<ul class="plain-list">
                ${this.generationHistory.slice().reverse().map(t=>D`<li>
                        ${e(`history.generation_closed`,{generation:t.generation,reset_at:W(t.reset_at),kwh:V((t.total_wh||0)/1e3,4),new_generation:t.new_generation})}
                      </li>`)}
              </ul>`}
      </div>
    `}};Q([F()],$.prototype,`view`,void 0),Q([F()],$.prototype,`profiles`,void 0),Q([F()],$.prototype,`providers`,void 0),Q([F()],$.prototype,`settings`,void 0),Q([F()],$.prototype,`reference`,void 0),Q([F()],$.prototype,`residual`,void 0),Q([F()],$.prototype,`reconcileStart`,void 0),Q([F()],$.prototype,`reconcileEnd`,void 0),Q([F()],$.prototype,`reconcileReport`,void 0),Q([F()],$.prototype,`trainStart`,void 0),Q([F()],$.prototype,`trainEnd`,void 0),Q([F()],$.prototype,`trainWindow`,void 0),Q([F()],$.prototype,`trainingResult`,void 0),Q([F()],$.prototype,`trainBusy`,void 0),Q([F()],$.prototype,`proposals`,void 0),Q([F()],$.prototype,`calibrationInfo`,void 0),Q([F()],$.prototype,`calibrationProposals`,void 0),Q([F()],$.prototype,`calibrationResult`,void 0),Q([F()],$.prototype,`calibrationBusy`,void 0),Q([F()],$.prototype,`loading`,void 0),Q([F()],$.prototype,`busy`,void 0),Q([F()],$.prototype,`error`,void 0),Q([F()],$.prototype,`message`,void 0),Q([F()],$.prototype,`draft`,void 0),Q([F()],$.prototype,`cells`,void 0),Q([F()],$.prototype,`validation`,void 0),Q([F()],$.prototype,`preview`,void 0),Q([F()],$.prototype,`revisions`,void 0),Q([F()],$.prototype,`revisionView`,void 0),Q([F()],$.prototype,`generationHistory`,void 0),Q([F()],$.prototype,`profileMeta`,void 0),$=Q([sn(`energyaccountant-panel`)],$)})();