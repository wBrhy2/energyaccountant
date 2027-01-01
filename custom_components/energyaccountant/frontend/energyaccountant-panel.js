(function(){var h=globalThis,g=h.ShadowRoot&&(h.ShadyCSS===void 0||h.ShadyCSS.nativeShadow)&&`adoptedStyleSheets`in Document.prototype&&`replace`in CSSStyleSheet.prototype,te=Symbol(),ie=new WeakMap,i=class{constructor(e,t,n){if(this._$cssResult$=!0,n!==te)throw Error("CSSResult is not constructable. Use `unsafeCSS` or `css` instead.");this.cssText=e,this.t=t}get styleSheet(){let e=this.o,t=this.t;if(g&&e===void 0){let n=t!==void 0&&t.length===1;n&&(e=ie.get(t)),e===void 0&&((this.o=e=new CSSStyleSheet).replaceSync(this.cssText),n&&ie.set(t,e))}return e}toString(){return this.cssText}},a=e=>new i(typeof e==`string`?e:e+``,void 0,te),o=(e,...t)=>new i(e.length===1?e[0]:t.reduce((t,n,r)=>t+(e=>{if(!0===e._$cssResult$)return e.cssText;if(typeof e==`number`)return e;throw Error(`Value passed to 'css' function must be a 'css' function result: `+e+`. Use 'unsafeCSS' to pass non-literal values, but take care to ensure page security.`)})(n)+e[r+1],e[0]),e,te),s=(e,t)=>{if(g)e.adoptedStyleSheets=t.map(e=>e instanceof CSSStyleSheet?e:e.styleSheet);else for(let n of t){let t=document.createElement(`style`),r=h.litNonce;r!==void 0&&t.setAttribute(`nonce`,r),t.textContent=n.cssText,e.appendChild(t)}},c=g?e=>e:e=>e instanceof CSSStyleSheet?(e=>{let t=``;for(let n of e.cssRules)t+=n.cssText;return a(t)})(e):e,{is:l,defineProperty:u,getOwnPropertyDescriptor:d,getOwnPropertyNames:f,getOwnPropertySymbols:p,getPrototypeOf:m}=Object,e=globalThis,t=e.trustedTypes,ee=t?t.emptyScript:``,n=e.reactiveElementPolyfillSupport,_=(e,t)=>e,v={toAttribute(e,t){switch(t){case Boolean:e=e?ee:null;break;case Object:case Array:e=e==null?e:JSON.stringify(e)}return e},fromAttribute(e,t){let n=e;switch(t){case Boolean:n=e!==null;break;case Number:n=e===null?null:Number(e);break;case Object:case Array:try{n=JSON.parse(e)}catch{n=null}}return n}},ne=(e,t)=>!l(e,t),re={attribute:!0,type:String,converter:v,reflect:!1,useDefault:!1,hasChanged:ne};Symbol.metadata??=Symbol(`metadata`),e.litPropertyMetadata??=new WeakMap;var y=class extends HTMLElement{static addInitializer(e){this._$Ei(),(this.l??=[]).push(e)}static get observedAttributes(){return this.finalize(),this._$Eh&&[...this._$Eh.keys()]}static createProperty(e,t=re){if(t.state&&(t.attribute=!1),this._$Ei(),this.prototype.hasOwnProperty(e)&&((t=Object.create(t)).wrapped=!0),this.elementProperties.set(e,t),!t.noAccessor){let n=Symbol(),r=this.getPropertyDescriptor(e,n,t);r!==void 0&&u(this.prototype,e,r)}}static getPropertyDescriptor(e,t,n){let{get:r,set:i}=d(this.prototype,e)??{get(){return this[t]},set(e){this[t]=e}};return{get:r,set(t){let a=r?.call(this);i?.call(this,t),this.requestUpdate(e,a,n)},configurable:!0,enumerable:!0}}static getPropertyOptions(e){return this.elementProperties.get(e)??re}static _$Ei(){if(this.hasOwnProperty(_(`elementProperties`)))return;let e=m(this);e.finalize(),e.l!==void 0&&(this.l=[...e.l]),this.elementProperties=new Map(e.elementProperties)}static finalize(){if(this.hasOwnProperty(_(`finalized`)))return;if(this.finalized=!0,this._$Ei(),this.hasOwnProperty(_(`properties`))){let e=this.properties,t=[...f(e),...p(e)];for(let n of t)this.createProperty(n,e[n])}let e=this[Symbol.metadata];if(e!==null){let t=litPropertyMetadata.get(e);if(t!==void 0)for(let[e,n]of t)this.elementProperties.set(e,n)}this._$Eh=new Map;for(let[e,t]of this.elementProperties){let n=this._$Eu(e,t);n!==void 0&&this._$Eh.set(n,e)}this.elementStyles=this.finalizeStyles(this.styles)}static finalizeStyles(e){let t=[];if(Array.isArray(e)){let n=new Set(e.flat(1/0).reverse());for(let e of n)t.unshift(c(e))}else e!==void 0&&t.push(c(e));return t}static _$Eu(e,t){let n=t.attribute;return!1===n?void 0:typeof n==`string`?n:typeof e==`string`?e.toLowerCase():void 0}constructor(){super(),this._$Ep=void 0,this.isUpdatePending=!1,this.hasUpdated=!1,this._$Em=null,this._$Ev()}_$Ev(){this._$ES=new Promise(e=>this.enableUpdating=e),this._$AL=new Map,this._$E_(),this.requestUpdate(),this.constructor.l?.forEach(e=>e(this))}addController(e){(this._$EO??=new Set).add(e),this.renderRoot!==void 0&&this.isConnected&&e.hostConnected?.()}removeController(e){this._$EO?.delete(e)}_$E_(){let e=new Map,t=this.constructor.elementProperties;for(let n of t.keys())this.hasOwnProperty(n)&&(e.set(n,this[n]),delete this[n]);e.size>0&&(this._$Ep=e)}createRenderRoot(){let e=this.shadowRoot??this.attachShadow(this.constructor.shadowRootOptions);return s(e,this.constructor.elementStyles),e}connectedCallback(){this.renderRoot??=this.createRenderRoot(),this.enableUpdating(!0),this._$EO?.forEach(e=>e.hostConnected?.())}enableUpdating(e){}disconnectedCallback(){this._$EO?.forEach(e=>e.hostDisconnected?.())}attributeChangedCallback(e,t,n){this._$AK(e,n)}_$ET(e,t){let n=this.constructor.elementProperties.get(e),r=this.constructor._$Eu(e,n);if(r!==void 0&&!0===n.reflect){let i=(n.converter?.toAttribute===void 0?v:n.converter).toAttribute(t,n.type);this._$Em=e,i==null?this.removeAttribute(r):this.setAttribute(r,i),this._$Em=null}}_$AK(e,t){let n=this.constructor,r=n._$Eh.get(e);if(r!==void 0&&this._$Em!==r){let e=n.getPropertyOptions(r),i=typeof e.converter==`function`?{fromAttribute:e.converter}:e.converter?.fromAttribute===void 0?v:e.converter;this._$Em=r;let a=i.fromAttribute(t,e.type);this[r]=a??this._$Ej?.get(r)??a,this._$Em=null}}requestUpdate(e,t,n,r=!1,i){if(e!==void 0){let a=this.constructor;if(!1===r&&(i=this[e]),n??=a.getPropertyOptions(e),!((n.hasChanged??ne)(i,t)||n.useDefault&&n.reflect&&i===this._$Ej?.get(e)&&!this.hasAttribute(a._$Eu(e,n))))return;this.C(e,t,n)}!1===this.isUpdatePending&&(this._$ES=this._$EP())}C(e,t,{useDefault:n,reflect:r,wrapped:i},a){n&&!(this._$Ej??=new Map).has(e)&&(this._$Ej.set(e,a??t??this[e]),!0!==i||a!==void 0)||(this._$AL.has(e)||(this.hasUpdated||n||(t=void 0),this._$AL.set(e,t)),!0===r&&this._$Em!==e&&(this._$Eq??=new Set).add(e))}async _$EP(){this.isUpdatePending=!0;try{await this._$ES}catch(e){Promise.reject(e)}let e=this.scheduleUpdate();return e!=null&&await e,!this.isUpdatePending}scheduleUpdate(){return this.performUpdate()}performUpdate(){if(!this.isUpdatePending)return;if(!this.hasUpdated){if(this.renderRoot??=this.createRenderRoot(),this._$Ep){for(let[e,t]of this._$Ep)this[e]=t;this._$Ep=void 0}let e=this.constructor.elementProperties;if(e.size>0)for(let[t,n]of e){let{wrapped:e}=n,r=this[t];!0!==e||this._$AL.has(t)||r===void 0||this.C(t,void 0,n,r)}}let e=!1,t=this._$AL;try{(e=this.shouldUpdate(t))?(this.willUpdate(t),this._$EO?.forEach(e=>e.hostUpdate?.()),this.update(t)):this._$EM()}catch(t){throw e=!1,this._$EM(),t}e&&this._$AE(t)}willUpdate(e){}_$AE(e){this._$EO?.forEach(e=>e.hostUpdated?.()),this.hasUpdated||(this.hasUpdated=!0,this.firstUpdated(e)),this.updated(e)}_$EM(){this._$AL=new Map,this.isUpdatePending=!1}get updateComplete(){return this.getUpdateComplete()}getUpdateComplete(){return this._$ES}shouldUpdate(e){return!0}update(e){this._$Eq&&=this._$Eq.forEach(e=>this._$ET(e,this[e])),this._$EM()}updated(e){}firstUpdated(e){}};y.elementStyles=[],y.shadowRootOptions={mode:`open`},y[_(`elementProperties`)]=new Map,y[_(`finalized`)]=new Map,n?.({ReactiveElement:y}),(e.reactiveElementVersions??=[]).push(`2.1.2`);var r=globalThis,ae=e=>e,b=r.trustedTypes,oe=b?b.createPolicy(`lit-html`,{createHTML:e=>e}):void 0,se=`$lit$`,x=`lit$${Math.random().toFixed(9).slice(2)}$`,ce=`?`+x,le=`<${ce}>`,S=document,C=()=>S.createComment(``),w=e=>e===null||typeof e!=`object`&&typeof e!=`function`,ue=Array.isArray,de=e=>ue(e)||typeof e?.[Symbol.iterator]==`function`,et=`[ 	
\f\r]`,T=/<(?:(!--|\/[^a-zA-Z])|(\/?[a-zA-Z][^>\s]*)|(\/?$))/g,tt=/-->/g,nt=/>/g,E=RegExp(`>|${et}(?:([^\\s"'>=/]+)(${et}*=${et}*(?:[^ 	
\f\r"'\`<>=]|("|')|))|$)`,`g`),rt=/'/g,it=/"/g,at=/^(?:script|style|textarea|title)$/i,D=(e=>(t,...n)=>({_$litType$:e,strings:t,values:n}))(1),O=Symbol.for(`lit-noChange`),k=Symbol.for(`lit-nothing`),ot=new WeakMap,A=S.createTreeWalker(S,129);function st(e,t){if(!ue(e)||!e.hasOwnProperty(`raw`))throw Error(`invalid template strings array`);return oe===void 0?t:oe.createHTML(t)}var ct=(e,t)=>{let n=e.length-1,r=[],i,a=t===2?`<svg>`:t===3?`<math>`:``,o=T;for(let t=0;t<n;t++){let n=e[t],s,c,l=-1,u=0;for(;u<n.length&&(o.lastIndex=u,(c=o.exec(n))!==null);)u=o.lastIndex,o===T?c[1]===`!--`?o=tt:c[1]===void 0?c[2]===void 0?c[3]!==void 0&&(o=E):(at.test(c[2])&&(i=RegExp(`</`+c[2],`g`)),o=E):o=nt:o===E?c[0]===`>`?(o=i??T,l=-1):c[1]===void 0?l=-2:(l=o.lastIndex-c[2].length,s=c[1],o=c[3]===void 0?E:c[3]===`"`?it:rt):o===it||o===rt?o=E:o===tt||o===nt?o=T:(o=E,i=void 0);let d=o===E&&e[t+1].startsWith(`/>`)?` `:``;a+=o===T?n+le:l>=0?(r.push(s),n.slice(0,l)+se+n.slice(l)+x+d):n+x+(l===-2?t:d)}return[st(e,a+(e[n]||`<?>`)+(t===2?`</svg>`:t===3?`</math>`:``)),r]},lt=class e{constructor({strings:t,_$litType$:n},r){let i;this.parts=[];let a=0,o=0,s=t.length-1,c=this.parts,[l,u]=ct(t,n);if(this.el=e.createElement(l,r),A.currentNode=this.el.content,n===2||n===3){let e=this.el.content.firstChild;e.replaceWith(...e.childNodes)}for(;(i=A.nextNode())!==null&&c.length<s;){if(i.nodeType===1){if(i.hasAttributes())for(let e of i.getAttributeNames())if(e.endsWith(se)){let t=u[o++],n=i.getAttribute(e).split(x),r=/([.?@])?(.*)/.exec(t);c.push({type:1,index:a,name:r[2],strings:n,ctor:r[1]===`.`?dt:r[1]===`?`?en:r[1]===`@`?tn:N}),i.removeAttribute(e)}else e.startsWith(x)&&(c.push({type:6,index:a}),i.removeAttribute(e));if(at.test(i.tagName)){let e=i.textContent.split(x),t=e.length-1;if(t>0){i.textContent=b?b.emptyScript:``;for(let n=0;n<t;n++)i.append(e[n],C()),A.nextNode(),c.push({type:2,index:++a});i.append(e[t],C())}}}else if(i.nodeType===8){if(i.data===ce)c.push({type:2,index:a});else{let e=-1;for(;(e=i.data.indexOf(x,e+1))!==-1;)c.push({type:7,index:a}),e+=x.length-1}}a++}}static createElement(e,t){let n=S.createElement(`template`);return n.innerHTML=e,n}};function j(e,t,n=e,r){if(t===O)return t;let i=r===void 0?n._$Cl:n._$Co?.[r],a=w(t)?void 0:t._$litDirective$;return i?.constructor!==a&&(i?._$AO?.(!1),a===void 0?i=void 0:(i=new a(e))._$AT(e,n,r),r===void 0?n._$Cl=i:(n._$Co??=[])[r]=i),i!==void 0&&(t=j(e,i._$AS(e,t.values),i,r)),t}var ut=class{constructor(e,t){this._$AV=[],this._$AN=void 0,this._$AD=e,this._$AM=t}get parentNode(){return this._$AM.parentNode}get _$AU(){return this._$AM._$AU}u(e){let{el:{content:t},parts:n}=this._$AD,r=(e?.creationScope??S).importNode(t,!0);A.currentNode=r;let i=A.nextNode(),a=0,o=0,s=n[0];for(;s!==void 0;){if(a===s.index){let t;s.type===2?t=new M(i,i.nextSibling,this,e):s.type===1?t=new s.ctor(i,s.name,s.strings,this,e):s.type===6&&(t=new nn(i,this,e)),this._$AV.push(t),s=n[++o]}a!==s?.index&&(i=A.nextNode(),a++)}return A.currentNode=S,r}p(e){let t=0;for(let n of this._$AV)n!==void 0&&(n.strings===void 0?n._$AI(e[t]):(n._$AI(e,n,t),t+=n.strings.length-2)),t++}},M=class e{get _$AU(){return this._$AM?._$AU??this._$Cv}constructor(e,t,n,r){this.type=2,this._$AH=k,this._$AN=void 0,this._$AA=e,this._$AB=t,this._$AM=n,this.options=r,this._$Cv=r?.isConnected??!0}get parentNode(){let e=this._$AA.parentNode,t=this._$AM;return t!==void 0&&e?.nodeType===11&&(e=t.parentNode),e}get startNode(){return this._$AA}get endNode(){return this._$AB}_$AI(e,t=this){e=j(this,e,t),w(e)?e===k||e==null||e===``?(this._$AH!==k&&this._$AR(),this._$AH=k):e!==this._$AH&&e!==O&&this._(e):e._$litType$===void 0?e.nodeType===void 0?de(e)?this.k(e):this._(e):this.T(e):this.$(e)}O(e){return this._$AA.parentNode.insertBefore(e,this._$AB)}T(e){this._$AH!==e&&(this._$AR(),this._$AH=this.O(e))}_(e){this._$AH!==k&&w(this._$AH)?this._$AA.nextSibling.data=e:this.T(S.createTextNode(e)),this._$AH=e}$(e){let{values:t,_$litType$:n}=e,r=typeof n==`number`?this._$AC(e):(n.el===void 0&&(n.el=lt.createElement(st(n.h,n.h[0]),this.options)),n);if(this._$AH?._$AD===r)this._$AH.p(t);else{let e=new ut(r,this),n=e.u(this.options);e.p(t),this.T(n),this._$AH=e}}_$AC(e){let t=ot.get(e.strings);return t===void 0&&ot.set(e.strings,t=new lt(e)),t}k(t){ue(this._$AH)||(this._$AH=[],this._$AR());let n=this._$AH,r,i=0;for(let a of t)i===n.length?n.push(r=new e(this.O(C()),this.O(C()),this,this.options)):r=n[i],r._$AI(a),i++;i<n.length&&(this._$AR(r&&r._$AB.nextSibling,i),n.length=i)}_$AR(e=this._$AA.nextSibling,t){for(this._$AP?.(!1,!0,t);e!==this._$AB;){let t=ae(e).nextSibling;ae(e).remove(),e=t}}setConnected(e){this._$AM===void 0&&(this._$Cv=e,this._$AP?.(e))}},N=class{get tagName(){return this.element.tagName}get _$AU(){return this._$AM._$AU}constructor(e,t,n,r,i){this.type=1,this._$AH=k,this._$AN=void 0,this.element=e,this.name=t,this._$AM=r,this.options=i,n.length>2||n[0]!==``||n[1]!==``?(this._$AH=Array(n.length-1).fill(new String),this.strings=n):this._$AH=k}_$AI(e,t=this,n,r){let i=this.strings,a=!1;if(i===void 0)e=j(this,e,t,0),(a=!w(e)||e!==this._$AH&&e!==O)&&(this._$AH=e);else{let r=e,o,s;for(e=i[0],o=0;o<i.length-1;o++)(s=j(this,r[n+o],t,o))===O&&(s=this._$AH[o]),a||=!w(s)||s!==this._$AH[o],s===k?e=k:e!==k&&(e+=(s??``)+i[o+1]),this._$AH[o]=s}a&&!r&&this.j(e)}j(e){e===k?this.element.removeAttribute(this.name):this.element.setAttribute(this.name,e??``)}},dt=class extends N{constructor(){super(...arguments),this.type=3}j(e){this.element[this.name]=e===k?void 0:e}},en=class extends N{constructor(){super(...arguments),this.type=4}j(e){this.element.toggleAttribute(this.name,!!e&&e!==k)}},tn=class extends N{constructor(e,t,n,r,i){super(e,t,n,r,i),this.type=5}_$AI(e,t=this){if((e=j(this,e,t,0)??k)===O)return;let n=this._$AH,r=e===k&&n!==k||e.capture!==n.capture||e.once!==n.once||e.passive!==n.passive,i=e!==k&&(n===k||r);r&&this.element.removeEventListener(this.name,this,n),i&&this.element.addEventListener(this.name,this,e),this._$AH=e}handleEvent(e){typeof this._$AH==`function`?this._$AH.call(this.options?.host??this.element,e):this._$AH.handleEvent(e)}},nn=class{constructor(e,t,n){this.element=e,this.type=6,this._$AN=void 0,this._$AM=t,this.options=n}get _$AU(){return this._$AM._$AU}_$AI(e){j(this,e)}},rn={M:se,P:x,A:ce,C:1,L:ct,R:ut,D:de,V:j,I:M,H:N,N:en,U:tn,B:dt,F:nn};(0,r.litHtmlPolyfillSupport)?.(lt,M),(r.litHtmlVersions??=[]).push(`3.3.3`);var an=(e,t,n)=>{let r=n?.renderBefore??t,i=r._$litPart$;if(i===void 0){let e=n?.renderBefore??null;r._$litPart$=i=new M(t.insertBefore(C(),e),e,void 0,n??{})}return i._$AI(e),i},on=globalThis,P=class extends y{constructor(){super(...arguments),this.renderOptions={host:this},this._$Do=void 0}createRenderRoot(){let e=super.createRenderRoot();return this.renderOptions.renderBefore??=e.firstChild,e}update(e){let t=this.render();this.hasUpdated||(this.renderOptions.isConnected=this.isConnected),super.update(e),this._$Do=an(t,this.renderRoot,this.renderOptions)}connectedCallback(){super.connectedCallback(),this._$Do?.setConnected(!0)}disconnectedCallback(){super.disconnectedCallback(),this._$Do?.setConnected(!1)}render(){return O}};P._$litElement$=!0,P.finalized=!0,on.litElementHydrateSupport?.({LitElement:P}),(0,on.litElementPolyfillSupport)?.({LitElement:P}),(on.litElementVersions??=[]).push(`4.2.2`);var sn=e=>(t,n)=>{n===void 0?customElements.define(e,t):n.addInitializer(()=>{customElements.define(e,t)})},cn={attribute:!0,type:String,converter:v,reflect:!1,hasChanged:ne},ln=(e=cn,t,n)=>{let{kind:r,metadata:i}=n,a=globalThis.litPropertyMetadata.get(i);if(a===void 0&&globalThis.litPropertyMetadata.set(i,a=new Map),r===`setter`&&((e=Object.create(e)).wrapped=!0),a.set(n.name,e),r===`accessor`){let{name:r}=n;return{set(n){let i=t.get.call(this);t.set.call(this,n),this.requestUpdate(r,i,e,!0,n)},init(t){return t!==void 0&&this.C(r,void 0,e,t),t}}}if(r===`setter`){let{name:r}=n;return function(n){let i=this[r];t.call(this,n),this.requestUpdate(r,i,e,!0,n)}}throw Error(`Unsupported decorator location: `+r)};function F(e){return(t,n)=>typeof n==`object`?ln(e,t,n):((e,t,n)=>{let r=t.hasOwnProperty(n);return t.constructor.createProperty(n,e),r?Object.getOwnPropertyDescriptor(t,n):void 0})(e,t,n)}function I(e){return F({...e,state:!0,attribute:!1})}var un={ATTRIBUTE:1,CHILD:2,PROPERTY:3,BOOLEAN_ATTRIBUTE:4,EVENT:5,ELEMENT:6},dn=e=>(...t)=>({_$litDirective$:e,values:t}),er=class{constructor(e){}get _$AU(){return this._$AM._$AU}_$AT(e,t,n){this._$Ct=e,this._$AM=t,this._$Ci=n}_$AS(e,t){return this.update(e,t)}update(e,t){return this.render(...t)}},{I:tr}=rn,nr=e=>e,rr=()=>document.createComment(``),L=(e,t,n)=>{let r=e._$AA.parentNode,i=t===void 0?e._$AB:t._$AA;if(n===void 0)n=new tr(r.insertBefore(rr(),i),r.insertBefore(rr(),i),e,e.options);else{let t=n._$AB.nextSibling,a=n._$AM,o=a!==e;if(o){let t;n._$AQ?.(e),n._$AM=e,n._$AP!==void 0&&(t=e._$AU)!==a._$AU&&n._$AP(t)}if(t!==i||o){let e=n._$AA;for(;e!==t;){let t=nr(e).nextSibling;nr(r).insertBefore(e,i),e=t}}}return n},R=(e,t,n=e)=>(e._$AI(t,n),e),ir={},ar=(e,t=ir)=>e._$AH=t,or=e=>e._$AH,sr=e=>{e._$AR(),e._$AA.remove()},cr=(e,t,n)=>{let r=new Map;for(let i=t;i<=n;i++)r.set(e[i],i);return r},z=dn(class extends er{constructor(e){if(super(e),e.type!==un.CHILD)throw Error(`repeat() can only be used in text expressions`)}dt(e,t,n){let r;n===void 0?n=t:t!==void 0&&(r=t);let i=[],a=[],o=0;for(let t of e)i[o]=r?r(t,o):o,a[o]=n(t,o),o++;return{values:a,keys:i}}render(e,t,n){return this.dt(e,t,n).values}update(e,[t,n,r]){let i=or(e),{values:a,keys:o}=this.dt(t,n,r);if(!Array.isArray(i))return this.ut=o,a;let s=this.ut??=[],c=[],l,u,d=0,f=i.length-1,p=0,m=a.length-1;for(;d<=f&&p<=m;)if(i[d]===null)d++;else if(i[f]===null)f--;else if(s[d]===o[p])c[p]=R(i[d],a[p]),d++,p++;else if(s[f]===o[m])c[m]=R(i[f],a[m]),f--,m--;else if(s[d]===o[m])c[m]=R(i[d],a[m]),L(e,c[m+1],i[d]),d++,m--;else if(s[f]===o[p])c[p]=R(i[f],a[p]),L(e,i[d],i[f]),f--,p++;else if(l===void 0&&(l=cr(o,p,m),u=cr(s,d,f)),l.has(s[d])){if(l.has(s[f])){let t=u.get(o[p]),n=t===void 0?null:i[t];if(n===null){let t=L(e,i[d]);R(t,a[p]),c[p]=t}else c[p]=R(n,a[p]),L(e,i[d],n),i[t]=null;p++}else sr(i[f]),f--}else sr(i[d]),d++;for(;p<=m;){let t=L(e,c[m+1]);R(t,a[p]),c[p++]=t}for(;d<=f;){let e=i[d++];e!==null&&sr(e)}return this.ut=o,ar(e,c),O}}),lr=o`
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
`,ur=o`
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
  .tabs {
    display: flex;
    gap: var(--ea-space-1);
    border-bottom: 1px solid var(--ea-border);
    margin-bottom: var(--ea-space-4);
    overflow-x: auto;
  }
  .tab {
    appearance: none;
    border: none;
    background: transparent;
    color: var(--secondary-text-color);
    font: inherit;
    font-size: var(--ea-font-md);
    padding: 10px 14px;
    cursor: pointer;
    border-bottom: 2px solid transparent;
    min-height: var(--ea-touch);
    white-space: nowrap;
  }
  .tab:hover {
    color: var(--primary-text-color);
  }
  .tab[aria-current="page"] {
    color: var(--primary-color);
    border-bottom-color: var(--primary-color);
    font-weight: 500;
  }
  .savings-header {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(180px, 1fr));
    gap: var(--ea-space-4);
  }
  .savings-metric {
    display: flex;
    flex-direction: column;
    gap: 2px;
  }
  .savings-value {
    font-size: 28px;
    font-weight: 500;
    line-height: 1.2;
  }
  .card.readonly {
    opacity: 0.72;
  }
  .disabled-field {
    opacity: 1;
  }
  .disabled-field > span {
    color: var(--secondary-text-color);
  }
  input:disabled,
  select:disabled,
  textarea:disabled {
    background: var(--ea-fill);
    color: var(--secondary-text-color);
    -webkit-text-fill-color: var(--secondary-text-color);
    opacity: 1;
    cursor: not-allowed;
    border-color: var(--ea-border);
  }
  .section-collapse {
    padding: 0;
    overflow: hidden;
  }
  .section-collapse > .section-summary {
    padding: var(--ea-space-4);
    cursor: pointer;
    list-style-position: inside;
    min-height: var(--ea-touch);
  }
  .section-collapse > .section-summary .section-title {
    font-size: var(--ea-font-lg);
    font-weight: 500;
  }
  .section-collapse-body {
    padding: 0 var(--ea-space-4) var(--ea-space-4);
  }
  .section-collapse-body > .card {
    border: none;
    margin: 0;
    padding: 0;
    background: transparent;
  }
  .section-collapse-body > .card > h2:first-child {
    display: none;
  }
  .section-summary {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: var(--ea-space-2);
    flex-wrap: wrap;
    font-size: var(--ea-font-sm);
    color: var(--primary-text-color);
    min-height: 28px;
  }
  .section-title {
    display: inline-flex;
    align-items: center;
    gap: var(--ea-space-2);
    font-weight: 500;
  }
  .section-summary-text {
    overflow-wrap: anywhere;
    text-align: right;
  }
  details.subsection {
    margin-top: var(--ea-space-4);
    border-top: 1px solid var(--ea-border);
    padding-top: var(--ea-space-2);
  }
  details.subsection > .section-body {
    padding-top: var(--ea-space-2);
  }
  .readonly-block {
    opacity: 1;
  }
  .field textarea.input {
    min-height: 72px;
    font-family: monospace;
    font-size: var(--ea-font-xs);
    resize: vertical;
  }
  .proposal-card {
    border: 1px solid var(--ea-border);
    border-radius: var(--ea-radius-sm);
    padding: var(--ea-space-3);
    margin-bottom: var(--ea-space-3);
  }
  .proposal-card:last-child {
    margin-bottom: 0;
  }
  .savings-line {
    font-size: var(--ea-font-sm);
    color: var(--secondary-text-color);
  }
  @media (prefers-reduced-motion: reduce) {
    * {
      animation: none !important;
      transition: none !important;
    }
  }
`;function B(e,t,n,r){var i=arguments.length,a=i<3?t:r===null?r=Object.getOwnPropertyDescriptor(t,n):r,o;if(typeof Reflect==`object`&&typeof Reflect.decorate==`function`)a=Reflect.decorate(e,t,n,r);else for(var s=e.length-1;s>=0;s--)(o=e[s])&&(a=(i<3?o(a):i>3?o(t,n,a):o(t,n))||a);return i>3&&a&&Object.defineProperty(t,n,a),a}var V=class extends P{constructor(...e){super(...e),this.value=``,this.placeholder=``,this.emptyMessage=`No matching suggestions.`,this.disabled=!1,this.suggestions=[],this._open=!1,this._search=``,this._active=-1}static{this.styles=[lr,o`
      :host {
        display: block;
        position: relative;
        min-width: 0;
      }
      .wrap {
        position: relative;
      }
      .input {
        width: 100%;
        box-sizing: border-box;
        min-height: 40px;
        padding: 8px 10px;
        border-radius: var(--ea-radius-sm);
        border: 1px solid var(--ea-border);
        background: var(--ea-surface, var(--card-background-color));
        color: var(--primary-text-color);
        font: inherit;
        font-size: var(--ea-font-md);
      }
      .input:focus-visible {
        outline: 2px solid var(--primary-color);
        outline-offset: 2px;
      }
      .input:disabled {
        opacity: 0.65;
      }
      .menu {
        position: absolute;
        z-index: 30;
        top: calc(100% + 4px);
        left: 0;
        right: 0;
        max-height: 260px;
        overflow-y: auto;
        background: var(--card-background-color, var(--primary-background-color));
        border: 1px solid var(--divider-color);
        border-radius: var(--ea-radius-sm);
        box-shadow:
          0 1px 3px rgb(0 0 0 / 12%),
          0 8px 24px rgb(0 0 0 / 22%);
        padding: 4px;
      }
      .option {
        display: flex;
        flex-direction: column;
        gap: 2px;
        width: 100%;
        text-align: left;
        border: none;
        background: transparent;
        color: var(--primary-text-color);
        padding: 7px 8px;
        border-radius: 6px;
        cursor: pointer;
        font: inherit;
      }
      .option:hover,
      .option.active {
        background: color-mix(in srgb, var(--primary-color) 12%, transparent);
      }
      .option-label {
        font-size: var(--ea-font-md);
        line-height: 1.3;
      }
      .option-hint {
        font-size: var(--ea-font-xs);
        color: var(--secondary-text-color);
        line-height: 1.3;
        overflow-wrap: anywhere;
      }
      .empty {
        padding: 10px;
        color: var(--secondary-text-color);
        font-size: var(--ea-font-sm);
      }
    `]}_filtered(){let e=this._search.trim().toLowerCase(),t=Array.isArray(this.suggestions)?this.suggestions:[];if(!e)return t.slice(0,50);let n=e.split(/\s+/).filter(Boolean);return t.filter(e=>{let t=`${e.value} ${e.label} ${e.hint}`.toLowerCase();return n.every(e=>t.includes(e))}).slice(0,50)}_emit(e){this.value=e,this.dispatchEvent(new CustomEvent(`value-changed`,{detail:{value:e},bubbles:!0,composed:!0}))}_onFocus(){this.disabled||(this._search=``,this._open=!0,this._active=-1)}_onBlur(){this._open=!1,this._active=-1}_onInput(e){let t=e.currentTarget.value;this._search=t,this._open=!0,this._active=-1,this._emit(t)}_select(e){this._open=!1,this._search=``,this._active=-1,this._emit(e.value)}_onKeydown(e){let t=this._filtered();e.key===`Escape`?this._open=!1:this._open&&t.length!==0&&(e.key===`ArrowDown`?(e.preventDefault(),this._active=(this._active+1)%t.length):e.key===`ArrowUp`?(e.preventDefault(),this._active=(this._active-1+t.length)%t.length):e.key===`Enter`&&this._active>=0&&(e.preventDefault(),this._select(t[this._active])))}render(){let e=this._filtered();return D`
      <div class="wrap">
        <input
          class="input"
          .value=${this.value}
          placeholder=${this.placeholder}
          ?disabled=${this.disabled}
          role="combobox"
          aria-expanded=${this._open?`true`:`false`}
          aria-autocomplete="list"
          autocomplete="off"
          @focus=${()=>this._onFocus()}
          @blur=${()=>this._onBlur()}
          @input=${e=>this._onInput(e)}
          @keydown=${e=>this._onKeydown(e)}
        />
        ${this._open&&e.length>0?D`
                <div class="menu" role="listbox">
                  ${e.map((e,t)=>D`
                      <button
                        type="button"
                        class="option ${t===this._active?`active`:``}"
                        role="option"
                        aria-selected=${t===this._active?`true`:`false`}
                        @pointerdown=${t=>{t.preventDefault(),this._select(e)}}
                      >
                        <span class="option-label">${e.label}</span>
                        <span class="option-hint">${e.hint}</span>
                      </button>
                    `)}
                </div>
              `:this._open?D`<div class="menu empty" role="status">${this.emptyMessage}</div>`:k}
      </div>
    `}};B([F({type:String})],V.prototype,`value`,void 0),B([F({type:String})],V.prototype,`placeholder`,void 0),B([F({type:String})],V.prototype,`emptyMessage`,void 0),B([F({type:Boolean,reflect:!0})],V.prototype,`disabled`,void 0),B([F({attribute:!1})],V.prototype,`suggestions`,void 0),B([I()],V.prototype,`_open`,void 0),B([I()],V.prototype,`_search`,void 0),B([I()],V.prototype,`_active`,void 0),V=B([sn(`ea-suggest-input`)],V);var dr=new Set([`W`,`kW`,`MW`,`mW`]),ei=new Set([`Wh`,`kWh`,`MWh`,`mWh`,`GWh`]),ti=new Set([`sensor`,`input_number`,`number`,`light`,`climate`,`fan`]),ni=new Set([`switch`,`light`,`climate`,`fan`,`input_boolean`,`input_select`,`binary_sensor`,`cover`,`select`]),ri=new Set([`friendly_name`,`unit_of_measurement`,`device_class`,`state_class`,`icon`,`supported_features`,`supported_color_modes`,`color_mode`,`effect_list`,`hvac_modes`,`preset_modes`,`source_list`,`options`]);function H(e,t){let n=e[t];return typeof n==`string`?n:``}function ii(e){return e.trim()!==``&&Number.isFinite(Number(e))}function ai(e){return Object.entries(e).some(([e,t])=>!ri.has(e)&&typeof t==`number`&&Number.isFinite(t))}function oi(e,t){let n=t.entities?.[e],r=n?.device_id?t.devices?.[n.device_id]:void 0,i=r?.name_by_user||r?.name||``,a=n?.area_id||r?.area_id||``;return{area:a&&t.areas?.[a]?.name||``,device:i}}function si(e,t,n){let r=e.split(`.`)[0]||``,i=t.attributes||{},a=`${H(i,`friendly_name`)} ${e}`.toLowerCase(),o=H(i,`unit_of_measurement`),s=H(i,`device_class`).toLowerCase();if(n===`power`)return s===`power`||dr.has(o)?0:r===`sensor`&&/power|watt|load|consumption|usage/.test(a)?1:r===`sensor`?2:/power|watt/.test(a)?3:4;if(n===`energy`)return s===`energy`||ei.has(o)?0:r===`sensor`&&/energy|kwh|meter|consumption|usage/.test(a)?1:r===`sensor`?2:/energy|kwh|meter/.test(a)?3:4;if(n===`axis_numeric`){let e=ti.has(r),n=ii(t.state),a=ai(i);return e&&n?0:n?1:e&&a?2:e?3:a?4:5}return n===`axis_categorical`?ni.has(r)?0:r===`sensor`?1:2:0}function ci(e,t,n={}){let r=Object.entries(e||{}).map(([e,r])=>{let i=r.attributes||{},a=H(i,`friendly_name`)||e,o=H(i,`unit_of_measurement`),s=H(i,`device_class`),c=`${r.state}${o?` ${o}`:``}`,l=oi(e,n),u=[e];return l.area&&u.push(l.area),l.device&&u.push(l.device),u.push(`now: ${c}`),t===`power`&&(s===`power`||dr.has(o))?u.push(`power sensor`):t===`energy`&&(s===`energy`||ei.has(o))?u.push(`energy sensor`):s&&u.push(s),{value:e,label:a,hint:u.join(` - `),score:si(e,r,t),entityId:e}});return r.sort((e,t)=>e.score-t.score||e.label.localeCompare(t.label)||e.entityId.localeCompare(t.entityId)),r.map(({value:e,label:t,hint:n})=>({value:e,label:t,hint:n}))}function li(e,t={}){let n=[];if(!e)return[];let r=`${e.state}`;n.push({value:``,label:`Main state (no attribute)`,hint:`uses the entity state: ${r}`,score:-1});for(let[r,i]of Object.entries(e.attributes||{})){let e=typeof i==`string`?i:JSON.stringify(i),a=typeof i==`number`&&Number.isFinite(i);n.push({value:r,label:r,hint:e.length>60?`${e.slice(0,57)}...`:e,score:t.numeric?+!a:0})}return n.sort((e,t)=>e.score-t.score||e.label.localeCompare(t.label)||e.value.localeCompare(t.value)),n.map(({value:e,label:t,hint:n})=>({value:e,label:t,hint:n}))}function U(e){return JSON.stringify(Object.keys(e||{}).sort().map(t=>[t,e[t]]))}function ui(e){let t=String(e??``).split(`,`).map(e=>e.trim()).filter(e=>e!==``);if(t.length===0)return{readings:[],watts:null,error:!1,empty:!0};let n=[];for(let e of t){let t=Number(e);if(!Number.isFinite(t)||t<0)return{readings:[],watts:null,error:!0,empty:!1};n.push(t)}return{readings:n,watts:n.reduce((e,t)=>e+t,0)/n.length,error:!1,empty:!1}}function di(e){if(e.some(e=>e.levels.length===0))return[];let t=[{}];for(let n of e){let e=[];for(let r of t)for(let t of n.levels)e.push({...r,[n.id]:t});t=e}return t}function ea(e){return e.reduce((e,t)=>e*Math.max(1,t.levels.length),1)}function W(e,t){return Object.entries(e||{}).sort((e,n)=>String(t[e[0]]||e[0]).localeCompare(String(t[n[0]]||n[0]))).map(([e,n])=>`${t[e]||e}: ${n}`).join(`, `)}function ta(e,t){let n={};for(let r of di(e)){let e=U(r),i=t?.[e];n[e]=i?{...i,coordinate:r}:{coordinate:r,text:``,readings:[],watts:null,error:!1}}return n}function na(e){let t={};for(let n of e||[]){let e=n.readings&&n.readings.length>0?n.readings.map(Number):n.watts!==null&&n.watts!==void 0?[Number(n.watts)]:[],r=e.length>0?e.reduce((e,t)=>e+t,0)/e.length:null;t[U(n.coordinate)]={coordinate:n.coordinate,text:e.join(`, `),readings:e,watts:r,error:!1}}return t}function ra(){return globalThis.crypto&&typeof globalThis.crypto.randomUUID==`function`?globalThis.crypto.randomUUID():`id-${Math.random().toString(36).slice(2)}-${Date.now().toString(36)}`}function ia(e=`categorical`){return{id:ra(),label:e===`numeric`?`Level`:`State`,kind:e,source_entity:``,attribute:``,unit:``,levels:e===`numeric`?[`0`,`100`]:[`off`,`on`]}}function aa(){return{axes:[],breakdown_axis_id:null,power_entity:``,energy_entity:``,power_unit:``,energy_unit:``,accounting_mode:`read_only`,provider:`thermalaccountant`,source_id:``}}function oa(e){let t=aa();return e===`table`&&(t.axes=[ia(`categorical`)]),{id:null,type:e,name:``,enabled:!0,organization:{area_id:``,device_id:``,target_entity:``},category:{id:``,params:{},entities:{}},config:t}}function sa(e){return(e.axes||[]).map(e=>{let t=(e.levels||[]).map(e=>String(e).trim()).filter(e=>e!==``),n;if(e.kind===`numeric`){n=[];for(let e of t){let t=Number(e);Number.isFinite(t)&&n.push(t)}}else n=t;return{id:e.id,label:(e.label||``).trim()||e.id,kind:e.kind,source_entity:(e.source_entity||``).trim(),attribute:(e.attribute||``).trim()||null,unit:(e.unit||``).trim()||null,levels:n}})}function ca(e,t={}){let n=e.config;if(e.type===`external_energy`)return{power_entity:(n.power_entity||``).trim()||null,energy_entity:(n.energy_entity||``).trim()||null,power_unit:(n.power_unit||``).trim()||null,energy_unit:(n.energy_unit||``).trim()||null,accounting_mode:n.accounting_mode||`read_only`};if(e.type===`estimator`)return{provider:(n.provider||``).trim(),source_id:(n.source_id||``).trim()};let r=sa(n).map(e=>({id:e.id,label:e.label,kind:e.kind,source_entity:e.source_entity,attribute:e.attribute,unit:e.unit,levels:e.levels})),i=[];for(let e of Object.values(t))e.readings&&e.readings.length!==0&&!e.error&&i.push({coordinate:e.coordinate,readings:e.readings});return{axes:r,cells:i,breakdown_axis_id:n.breakdown_axis_id||null}}function la(e){let t=e.config||{},n=oa(e.type||`table`);n.id=e.id,n.name=e.name||``,n.enabled=e.enabled!==!1,n.organization={area_id:e.organization?.area_id||``,device_id:e.organization?.device_id||``,target_entity:e.organization?.target_entity||``},n.category={id:e.category?.id||``,params:Object.fromEntries(Object.entries(e.category?.params||{}).map(([e,t])=>[e,typeof t==`number`?t:String(t??``)])),entities:Object.fromEntries(Object.entries(e.category?.entities||{}).map(([e,t])=>[e,t||``]))};let r={};return n.type===`external_energy`?(n.config.power_entity=t.power_entity||``,n.config.energy_entity=t.energy_entity||``,n.config.power_unit=t.power_unit||``,n.config.energy_unit=t.energy_unit||``,n.config.accounting_mode=t.accounting_mode||`read_only`):n.type===`estimator`?(n.config.provider=t.provider||`thermalaccountant`,n.config.source_id=t.source_id||``):(n.config.axes=(t.axes||[]).map(e=>({id:e.id,label:e.label||``,kind:e.kind,source_entity:e.source_entity||``,attribute:e.attribute||``,unit:e.unit||``,levels:(e.levels||[]).map(e=>String(e))})),n.config.breakdown_axis_id=t.breakdown_axis_id||null,r=na(t.cells)),{draft:n,cells:r}}function ua(e,t){let n={type:`energyaccountant/save_profile`,profile_type:e.type||`table`,name:e.name.trim(),enabled:!!e.enabled,organization:{area_id:e.organization.area_id.trim()||null,device_id:e.organization.device_id.trim()||null,target_entity:e.organization.target_entity.trim()||null},category:e.category?.id?{id:e.category.id,params:{...e.category.params},entities:Object.fromEntries(Object.entries(e.category.entities).map(([e,t])=>[e,t.trim()||null]))}:null,config:t};return e.id&&(n.profile_id=e.id),n}function da(e,t,n){let r=oa(`estimator`);return r.name=n||t||``,r.config.provider=e||`thermalaccountant`,r.config.source_id=t||``,r}var eo=`en-GB`;function G(e,t=2){if(e==null||e===``)return`-`;let n=typeof e==`number`?e:Number(e);return Number.isFinite(n)?new Intl.NumberFormat(eo,{maximumFractionDigits:t}).format(n):`-`}function to(e,t=1){if(e==null)return`-`;let n=typeof e==`number`?e:Number(e);return Number.isFinite(n)?`${G(n*100,t)}%`:`-`}function K(e,t=2){return e==null?`-`:`${G(e,t)} W`}function q(e,t=3){return e==null?`-`:`${G(e,t)} kWh`}function J(e){if(typeof e!=`string`||!e)return``;let t=new Date(e);return Number.isNaN(t.getTime())?e:new Intl.DateTimeFormat(eo,{dateStyle:`medium`,timeStyle:`short`}).format(t)}function no(e){let t=e=>String(e).padStart(2,`0`);return`${e.getFullYear()}-${t(e.getMonth()+1)}-${t(e.getDate())}T${t(e.getHours())}:${t(e.getMinutes())}`}function ro(e,t=new Date){return no(new Date(t.getTime()-e*24*3600*1e3))}function io(e){return new Date(e)}function Y(e){try{return JSON.stringify(e)}catch{return String(e)}}var ao={en:{"panel.title":`EnergyAccountant`,"panel.subtitle":`Track how much power and energy each device uses, and compare the total with your whole-home meter.`,"panel.loading":`Loading device profiles...`,"common.back":`Back to device profiles`,"common.save":`Save device profile`,"common.saving":`Saving...`,"common.validate":`Check device`,"common.refresh_preview":`Refresh estimate`,"common.dismiss":`Dismiss`,"common.remove":`Remove`,"common.add":`Add`,"common.close":`Close`,"common.none":`not used`,"common.view_snapshot":`View details`,"common.unknown":`unknown`,"common.no_matches":`No matching suggestions.`,"entities.no_matches":`No matching entities. Try a name or entity ID.`,"panel.issue_click_to_see":`Show details`,"panel.profiles_count":`{count} device profile(s)`,"panel.new_table":`Add measured device`,"panel.new_external":`Use existing sensors`,"panel.refresh_providers":`Refresh integrations`,"list.no_profiles":`No device profiles yet. Add a measured device, use sensors that already exist in Home Assistant, or add an integration estimate below.`,"list.type.table":`Measured device`,"list.type.external_energy":`Existing sensors`,"list.type.estimator":`Integration estimate`,"list.revision":`Version {revision} ({count} saved)`,"list.breakdown_selected":`energy split by input`,"list.ownership":`{ownership}`,"list.ownership_group":`Power: {power}. Energy: {energy}.`,"ownership.owned":`recorded by EnergyAccountant`,"ownership.external":`from an existing sensor`,"ownership.none":`not used`,"list.power":`Power`,"list.energy":`Energy`,"list.generation":`Energy resets`,"list.disabled":`Turned off`,"list.unavailable":`Unavailable: {reason}`,"list.edit":`Edit`,"list.enable":`Turn on`,"list.disable":`Turn off`,"list.delete":`Delete`,"list.delete_confirm":`Delete device profile "{name}"? Its version history and energy totals will be removed.`,"list.deleted":`Device profile deleted.`,"list.toggle_failed":`Could not update the device profile.`,"profile.section":`Device profile`,"profile.name":`Name`,"profile.name_placeholder":`Living room pump`,"profile.enabled":`Track this device`,"profile.area":`Area (optional)`,"profile.area_placeholder":`garage`,"profile.target":`Linked entity (optional)`,"profile.target_placeholder":`Start typing to search, for example switch.pump`,"profile.metadata_note":`Area and linked entity are labels to help you recognize this device in Home Assistant. Changing them or renaming the device profile does not change its energy history.`,"profile.saved":`Device profile saved.`,"profile.save_blocked":`Save blocked by the problems listed in Checks.`,"profile.name_required":`Enter a name for the device profile.`,"profile.cell_invalid":`The combination "{coordinate}" has invalid power readings.`,"axes.title":`Device inputs`,"axes.add":`Add input`,"axes.remove":`Remove input`,"axes.empty":`Add at least one input, such as a switch state or brightness level.`,"axes.axis_index":`Input {index}`,"axes.label":`Name`,"axes.label_placeholder":`Brightness`,"axes.kind":`Value type`,"axes.kind_categorical":`Choice (must match exactly)`,"axes.kind_numeric":`Number (values between entries are estimated)`,"axes.source":`Home Assistant entity`,"axes.source_placeholder":`Start typing to search, for example light.living_room`,"axes.source_help":`Start typing to search by name or entity ID. Entities that match this input type are listed first.`,"axes.source_no_matches":`No matching entities. Try a name or entity ID such as light.living_room.`,"axes.attribute":`Entity attribute (optional)`,"axes.attribute_placeholder":`Leave empty to use the main state, or choose an attribute`,"axes.attribute_help":`Leave empty to use the entity state. Choose an attribute to use a value such as brightness. For example, brightness on a light entity.`,"axes.attribute_no_matches":`No matching attributes.`,"axes.unit":`Unit (optional)`,"axes.unit_placeholder":`%`,"axes.levels_numeric":`Number values to measure (listed low to high)`,"axes.levels_categorical":`States to measure (listed in order)`,"axes.add_level":`Add value`,"axes.no_levels":`No values yet.`,"axes.live_choose":`Choose a Home Assistant entity to see its current value.`,"axes.live_missing":`This entity is not in Home Assistant right now.`,"axes.live_current":`Current value: {value}`,"axes.live_attribute_missing":`attribute not available`,"axes.max_axes":`A device profile can have at most 4 inputs.`,"breakdown.title":`Split energy by state`,"breakdown.axis":`Split by input`,"breakdown.none":`Do not split`,"breakdown.hint":`Optional. Creates one energy sensor for each value of a choice input, plus an Unattributed sensor for energy recorded before the split was turned on. Add either the total sensor or the split sensors to your Energy dashboard, not both, or the energy will be counted twice.`,"measurements.title":`Measured power`,"measurements.rebuild":`Rebuild combinations`,"measurements.hint":`Enter the power in watts this device uses for each combination of inputs. Separate several readings with commas and EnergyAccountant will average them.`,"measurements.coordinate":`Input combination`,"measurements.readings":`Measured power (W, comma separated)`,"measurements.average":`Average (W)`,"measurements.placeholder":`e.g. 12.5, 13.1`,"measurements.no_cells":`No combinations yet. Add at least one value to a device input to create them.`,"measurements.grid_too_large":`This would create {count} combinations; the limit is {max}. Remove some values from the inputs.`,"measurements.confirm_large":`This will give you {count} combinations to fill in. Continue?`,"measurements.invalid":`not a number`,"validation.title":`Checks`,"validation.waiting":`Running checks...`,"validation.valid":`Ready`,"validation.invalid":`Needs attention`,"validation.grid_size":`Combinations: {count}`,"validation.no_issues":`No problems found.`,"validation.fix_errors":`Fix the problems above first.`,"plan.title":`Still to measure`,"plan.waiting":`Building the list of missing measurements...`,"plan.fix_errors":`Fix the problems above to see what still needs measuring.`,"plan.summary":`{measured} of {total} combinations measured, {missing} still missing.`,"plan.all_measured":`Every combination has a measurement.`,"plan.showing_first":`Showing the first {shown} of {total} missing combinations.`,"plan.step":`{label} ({target}) = {level}`,"preview.title":`Current power estimate`,"preview.waiting":`Calculating current power...`,"preview.failed":`Could not calculate current power: {error}`,"preview.not_applicable":`Not used by this type of device profile.`,"preview.missing_corners":`Combinations not measured yet:`,"status.complete":`all devices available`,"status.incomplete":`some devices unavailable`,"status.reference_unavailable":`whole-home sensor unavailable`,"status.not_configured":`not set up`,"status.proposed":`waiting for approval`,"status.approved":`approved`,"status.rejected":`rejected`,"reason.missing_input":`Waiting for a required input`,"reason.invalid_input":`An input value is not valid`,"reason.unmatched_level":`The current state does not match any listed value`,"reason.missing_corner":`A required combination has not been measured yet`,"reason.invalid_config":`Fix the problems listed in Checks first`,"reason.disabled":`This device profile is turned off`,"reason.no_power_entity":`No power sensor selected`,"reason.no_energy_entity":`No energy sensor selected`,"reason.no_estimate":`The integration has no estimate right now`,"reason.unsupported_unit":`This unit is not supported`,"reason.source_missing":`The integration no longer reports this device`,"reason.provider_missing":`The integration is not loaded`,"reason.provider_unknown":`Unknown integration`,"reason.provider_unavailable":`The integration is unavailable`,"reason.version_mismatch":`This integration version is not supported`,"reason.model_version_missing":`The integration did not report a model version`,"reason.calibration_schema_missing":`The integration does not provide adjustable settings`,"reason.reference_missing":`The whole-home sensor is missing or unavailable`,"reason.reference_invalid":`The whole-home sensor value is not valid`,"reason.not_configured":`No whole-home sensor is selected`,"reason.not_applicable":`Not used by this type of device profile`,"reason.negative_residual":`Whole-home power is lower than the total of the tracked devices`,"reason.concurrent_source_change":`Another estimated device changed at the same time`,"reason.incomplete_coverage":`Some device profiles were unavailable during this period`,"reason.reference_unavailable":`The whole-home sensor is unavailable`,"reason.weak_excitation":`Not enough variation in the recorded states`,"reason.unexplained_change":`Unexplained change in whole-home usage`,"reason.insufficient_evidence":`Not enough usable samples yet`,"reason.no_meaningful_change":`No meaningful difference to correct`,"reason.outlier_window":`Unusual period excluded`,"external.title":`Use existing sensors`,"external.intro":`Use a power or energy sensor that already exists in Home Assistant, such as a smart plug, instead of estimating power from states.`,"external.power_entity":`Power sensor (optional)`,"external.power_help":`Live power in W or kW. Required only if EnergyAccountant should calculate energy from this sensor. Example: sensor.plug_power.`,"external.energy_entity":`Energy sensor`,"external.energy_help":`Running energy total in kWh, read as-is. Leave empty if EnergyAccountant should create a new energy sensor from the power sensor. Example: sensor.plug_energy.`,"external.power_placeholder":`Start typing to search, for example sensor.plug_power`,"external.energy_placeholder":`Start typing to search, for example sensor.plug_energy`,"external.mode":`Where the energy total comes from`,"external.mode_read_only":`Read the existing energy sensor (no new sensor is created)`,"external.mode_own_energy":`Calculate energy from the power sensor (creates a new energy sensor)`,"external.power_unit":`Power unit (optional)`,"external.power_unit_placeholder":`W or kW; empty reads the sensor's unit`,"external.energy_unit":`Energy unit (optional)`,"external.energy_unit_placeholder":`Wh or kWh; empty reads the sensor's unit`,"external.hint_read_only":`EnergyAccountant reads the existing energy sensor and does not create a duplicate. The power sensor is optional and is only shown as the current reading.`,"external.hint_own_energy":`EnergyAccountant creates a new energy sensor for this device and accumulates it from the power sensor. Leave the energy sensor empty in this mode.`,"estimator.title":`Estimated by another integration`,"estimator.provider":`Integration`,"estimator.provider_placeholder":`thermalaccountant`,"estimator.source_id":`Device ID in that integration`,"estimator.source_placeholder":`group:heat_pump`,"estimator.hint":`EnergyAccountant creates power and energy sensors for this device using the estimate reported by the integration. Each device ID is tracked as its own device. If the estimate is missing or the integration reloads, energy stops accumulating until a new estimate arrives. Missing time is never filled in.`,"trainer.title":`Learn power use from history`,"trainer.hint":`Estimate how much power this device uses in each state from your recorded Home Assistant history. Nothing changes automatically: approving a suggestion saves a new version and keeps earlier versions. This needs a whole-home power or energy sensor in the Whole-home meter section and subtracts the energy from your other enabled device profiles.`,"trainer.start":`From`,"trainer.end":`To`,"trainer.window":`Time window (seconds)`,"trainer.run":`Suggest values from history`,"trainer.running":`Reading history...`,"trainer.proposal_created":`Suggestion ready`,"trainer.rejected":`No suggestion created`,"trainer.proposals":`Suggestions`,"trainer.no_proposals":`No suggestions yet.`,"trainer.approve":`Approve and save as new version`,"trainer.reject":`Reject`,"trainer.base_revision":`based on version {revision}`,"trainer.approved_revision":`{base} -> {approved} approved`,"trainer.cells_background":`{cells} measured combinations, {background} always-on power, {start} to {end}, {window} s windows`,"trainer.diagnostics":`Why these numbers`,"trainer.approved_message":`Suggestion approved and saved as a new version.`,"trainer.rejected_message":`Suggestion rejected.`,"trainer.period_invalid":`Choose a start and end time.`,"trainer.range_invalid":`The end time must be after the start time.`,"trainer.window_invalid":`Time window must be between 60 and 3600 seconds.`,"trainer.save_requires_saved":`Save this device profile before learning from history.`,"history.title":`Saved versions`,"history.revision_line":`Version {revision} - in effect from {effective}`,"history.no_revisions":`No saved versions.`,"history.snapshot":`Version {revision} details`,"history.reset":`Reset energy total`,"history.external_readonly":`Energy comes from an existing sensor and cannot be reset here.`,"history.generations":`Energy resets`,"history.no_generations":`The energy total has not been reset.`,"history.generation_closed":`Reset #{generation} on {reset_at} at {kwh} kWh. The energy total now starts from reset #{new_generation}.`,"history.reset_confirm":`Reset the cumulative energy total for this device profile? A new reset starts and the previous total stays in the reset history.`,"history.reset_done":`Energy total reset.`,"providers.title":`Estimates from other integrations`,"providers.intro":`Integrations like ThermalAccountant can report power estimates for devices they manage. Add one here to track it in EnergyAccountant. Each physical device is tracked separately; rooms do not create separate devices.`,"providers.available":`Connected`,"providers.unavailable":`Unavailable: {reason}`,"providers.none":`No estimates found yet. ThermalAccountant appears here when it is loaded. You can still use measured devices or existing sensors without it.`,"providers.contract":`Integration API version {contract}, model {model} (supported: {supported})`,"providers.sources":`{count} device(s) reported, reloaded {reloads} time(s). Each physical device is tracked separately; rooms do not split a device.`,"providers.no_sources":`This integration is not reporting any devices.`,"providers.add_estimator":`Add device profile`,"providers.profile_badge":`Device profile: {name}`,"providers.no_estimate":`No estimate: {reason}`,"providers.mode":`mode {mode}`,"providers.missing":`missing: {missing}`,"providers.source_kind":`{kind} - {source_id}`,"providers.unknown":`unknown`,"reference.title":`Whole-home meter`,"reference.intro":`Choose the Home Assistant sensors that measure your whole home. Power is an instant reading (W). Energy is a running total (kWh). They are only compared with your device profiles and never used to change profile energy.`,"reference.power":`Whole-home power sensor (live reading)`,"reference.energy":`Whole-home energy sensor (running total)`,"reference.power_help":`Measures the power your house is using right now, in W or kW. Used for live unaccounted power and recent-history learning. Example: sensor.home_power.`,"reference.energy_help":`Measures the total energy your house has used, in kWh, and only increases. Used for period comparisons and history learning. It does not affect live power. Example: sensor.home_energy_total.`,"reference.power_placeholder":`Start typing to search, for example sensor.home_power`,"reference.energy_placeholder":`Start typing to search, for example sensor.home_energy_total`,"reference.save":`Save whole-home sensors`,"reference.saved":`Whole-home sensors saved.`,"reference.loading":`Loading whole-home readings...`,"reference.not_configured":`No whole-home power sensor is selected. Choose one above to see how much power your device profiles do not explain. This comparison never changes profile energy.`,"reference.label_power":`Whole-home power`,"reference.label_modeled":`Tracked devices total`,"reference.label_residual":`Unaccounted power`,"reference.incomplete":`Some device profiles are unavailable, so unaccounted power is incomplete. Devices without a reading:`,"reference.observe_hint":`This comparison only reports the difference. Unaccounted power is never added to a device profile.`,"reconcile.title":`Compare energy over a period`,"reconcile.intro":`Reads the energy Home Assistant has already recorded for your whole-home meter and each device profile for the time range you choose. Shows the totals, how much of the period has data, and any hours with no data. This is read-only and does not change sensors, totals, or history.`,"reconcile.start":`From`,"reconcile.end":`To`,"reconcile.run":`Compare`,"reconcile.hint":`Choose a start and end time, then click Compare to see how much energy Home Assistant recorded for your whole-home meter and each device profile during that period. It reads history only and does not change any sensor or total.`,"reconcile.complete":`All data available`,"reconcile.incomplete":`Some data missing`,"reconcile.buckets":`{start} to {end} - {count} hourly readings`,"reconcile.label_reference":`Whole-home meter`,"reconcile.label_modeled":`Tracked devices total`,"reconcile.label_residual":`Difference`,"reconcile.profile":`Device profile`,"reconcile.entity":`Energy sensor`,"reconcile.energy":`Energy`,"reconcile.coverage":`Coverage`,"reconcile.share":`Share of whole-home`,"reconcile.gaps":`Missing hours`,"reconcile.stats":`Data`,"reconcile.missing":`missing`,"reconcile.ok":`complete`,"reconcile.no_profiles":`No enabled device profiles in this period.`,"reconcile.missing_stats":`Home Assistant has no recorded statistics for these sensors in the chosen period. Those hours are shown as missing and are not counted as 0 kWh:`,"reconcile.gaps_title":`Hours with no recorded data:`,"reconcile.showing_gaps":`Showing the first {shown} of {total} missing hours.`,"reconcile.choose_period":`Choose a start and end time to compare.`,"reconcile.invalid_period":`The end time must be after the start time.`,"reconcile.kind_reference":`Whole-home meter`,"reconcile.kind_profile":`Device profile`,"calibration.title":`Adjust settings from history`,"calibration.hint":`EnergyAccountant can suggest small changes to this integration's estimate settings using periods when the whole-home meter and all other device profiles were available. Suggestions stay within the integration's limits and never apply automatically. Approving changes future estimates only; totals already recorded stay the same.`,"calibration.no_info":`No adjustable settings yet. Save this device profile first.`,"calibration.info":`Integration: {provider}. Device ID: {source_id}. Energy resets: {generation}.`,"calibration.accepted":`Active settings: {parameters} (applied {applied_at}).`,"calibration.defaults":`Using the integration's default settings.`,"calibration.evidence":`Usable samples: {usable} of {total}. Suggestions waiting: {pending}.`,"calibration.unavailable":`Integration unavailable: {reason}.`,"calibration.parameter":`Setting`,"calibration.default":`Default`,"calibration.min":`Minimum`,"calibration.max":`Maximum`,"calibration.shrinkage":`Keep close to current`,"calibration.description":`What it does`,"calibration.propose":`Suggest adjustments from history`,"calibration.evaluating":`Checking history...`,"calibration.proposal_created":`Suggestion ready for review`,"calibration.proposal_rejected":`No adjustment suggested`,"calibration.current_proposed":`Current {current} -> suggested {proposed}`,"calibration.generation_badge":`from before reset {base}`,"calibration.generation_approved":`{base} -> {approved} approved`,"calibration.approve":`Approve adjustment`,"calibration.reject":`Reject`,"calibration.proposals":`Suggestions`,"calibration.no_proposals":`No adjustment suggestions for this device.`,"calibration.conditions":`How this suggestion was calculated`,"calibration.approved_message":`Adjustment approved. Future estimates use the new settings; totals already recorded are unchanged.`,"calibration.rejected_message":`Adjustment rejected.`,"calibration.requires_saved":`Save this device profile before asking for adjustments.`,"diagnostics.samples":`Samples: {valid} usable of {total} windows; excluded {excluded}`,"diagnostics.background":`Always-on power: {value} at combination {coordinate}`,"diagnostics.background_unknown":`could not determine`,"diagnostics.fit_error":`Difference from history: RMSE {rmse} W, MAE {mae} W, R2 {r2}`,"diagnostics.holdout_error":`Test-period error: RMSE {rmse} W, MAE {mae} W`,"diagnostics.collinearity":`Inputs moving together: strong correlation {corr}, rank {rank}/{observed}, not independent: {deficient}`,"diagnostics.confounded_axes":`Inputs that moved together: {pairs}`,"diagnostics.unobserved_levels":`Values never observed: {levels}`,"diagnostics.unobserved_cells":`Combinations never observed: {count}`,"diagnostics.context_terms":`Time and context adjustments: {terms}`,"diagnostics.dropped_context_terms":`Time and context adjustments left out: {terms}`,"diagnostics.measurement_comparison":`Comparison with measured values: {count} combinations, max difference {difference} W`,"diagnostics.outliers":`Unusual samples downweighted: {count}`,"diagnostics.proposed_cells":`Suggested combinations: {count}`,"diagnostics.generation":`Energy resets: {generation}`,"diagnostics.model_contract":`Integration model / API version: {model} / {contract}`,"diagnostics.observed_scale":`Observed scale ratio: {ratio}`,"diagnostics.achievable_range":`Adjustable range ratio: {low} to {high}`,"diagnostics.current_parameters":`Current settings: {parameters}`,"diagnostics.pre_shrink":`Before keeping close to current: {parameters}`,"diagnostics.proposed_parameters":`Suggested settings: {parameters}`,"diagnostics.shrinkage":`Keep close to current: {shrinkage}`,"diagnostics.bounds":`Limits: {bounds}`,"diagnostics.best_fit_error":`Best response error: {error}`,"diagnostics.model_eval":`Integration model evaluations: {count}`,"diagnostics.evidence":`Evidence: {used} used of {total} samples; excluded {excluded}`,"diagnostics.period":`Evidence period: {start} to {end}`,"diagnostics.modes":`Modes: {modes}, confidence: {confidence}`,"diagnostics.predicted_observed":`Predicted power: {pred_min} to {pred_max} W; observed: {obs_min} to {obs_max} W`,"diagnostics.part_load":`Part load: {pl_min} to {pl_max}; delivered: {del_min} to {del_max} W`,"diagnostics.observed_missing":`-`,"tab.overview":`Overview`,"tab.loads":`Loads`,"tab.automations":`Automations`,"tab.settings":`Settings`,"savings.title":`Savings`,"savings.subtitle":`From automations EnergyAccountant suggested and you added.`,"savings.lifetime":`Lifetime saved`,"savings.projected":`Projected yearly`,"savings.no_projection":`Collecting data`,"savings.active":`Active automations`,"savings.confidence_line":`{verified} verified, {estimated} estimated, {collecting} collecting`,"overview.energy":`Energy use now`,"overview.power_now":`Current power`,"overview.accounted_energy":`Accounted energy`,"overview.unaccounted":`Unaccounted power`,"overview.profiles":`Devices online`,"overview.profiles_title":`Devices`,"overview.profile":`Device`,"overview.state":`State`,"overview.automation":`Automation active`,"tariff.title":`Electricity tariff`,"tariff.intro":`Point EnergyAccountant at the price and period sensors from your utility integration. When linked, you can reuse the same values ThermalAccountant reads instead of entering them twice.`,"tariff.not_enabled":`The tariff is not turned on.`,"tariff.unavailable":`No tariff source is reporting right now.`,"tariff.current_tier":`Current period`,"tariff.current_rate":`Current price`,"tariff.next_change":`Next change`,"tariff.stale":`ThermalAccountant is not reporting; the cached values are shown read-only and are not used for new savings.`,"tariff.tier.peak":`Peak`,"tariff.tier.mid":`Mid`,"tariff.tier.off":`Off-peak`,"tariff.tier.ultra_low":`Ultra low`,"tariff.tier.unknown":`Unknown`,"tariff.invalid_threshold":`Enter a number for the tariff threshold or leave it empty.`,"tariff.invalid_json":`{field} is not valid JSON.`,"tariff.saved":`Tariff settings saved.`,"tariff.enabled":`Use time-of-use pricing`,"tariff.tier_source":`Read the period from`,"tariff.lookahead":`Lookahead source`,"tariff.next_tier":`Tier after the next change`,"tariff.rate_entity":`Price sensor`,"tariff.period_entity":`Period sensor`,"tariff.next_change_entity":`Next change time sensor`,"tariff.next_rate_entity":`Next price sensor`,"tariff.next_period_entity":`Next period sensor`,"tariff.thresholds":`Price thresholds`,"tariff.tou_peak_threshold":`Peak price from`,"tariff.tou_mid_threshold":`Mid price from`,"tariff.tou_ultra_threshold":`Ultra low price up to`,"tariff.advanced":`Advanced`,"tariff.tou_period_aliases":`Period names (JSON object from raw state to tier)`,"tariff.tou_rate_windows":`Manual rate windows (JSON list)`,"tariff.tou_flag_entities":`Period flag entities (JSON object from tier to entity)`,"tariff.tou_calendar_entities":`Tariff calendars (JSON list)`,"tariff.tou_extra_tiers":`Extra tiers (JSON list)`,"tariff.reuse_thermalaccountant":`Reuse values from ThermalAccountant`,"tariff.reuse_active":`Showing the values EnergyAccountant is reading from ThermalAccountant.`,"tariff.synced_at":`read at {time}`,"tariff.reuse_stale":`ThermalAccountant is not available. The last synced values are shown read-only.`,"tariff.save":`Save tariff settings`,"tariff.edit_in_ta":`Edit these values in ThermalAccountant`,"automations.intro":`Suggestions come from your measured devices. Adding one creates a Home Assistant automation with an EnergyAccountant header, and its savings are measured from then on.`,"automations.scan":`Find suggestions`,"automations.scanning":`Looking...`,"automations.manual_add":`Add this automation manually`,"automations.manual_add_help":`Home Assistant refused the direct add, for example because automations are edited in YAML mode. Paste this JSON into an automation and keep the id.`,"automations.suggestions":`Suggested automations`,"automations.no_suggestions":`No suggestions right now. Run Find suggestions after your devices have measurements.`,"automations.added_title":`Automations and savings`,"automations.none_added":`No automations added yet.`,"automations.add":`Add automation`,"automations.evidence":`{watts} W standby ({source} at {level}). Turns off {target} after {minutes} minutes.`,"automations.confidence.verified":`Verified`,"automations.confidence.estimated":`Estimated`,"automations.confidence.collecting":`Collecting`,"automations.confidence.pending":`Waiting for Home Assistant`,"automations.saved_line":`Saved {cost} ({energy})`,"automations.projected_line":`Yearly projection {cost}`,"automations.days_line":`{days} day(s) tracked`,"automations.ha_missing":`Home Assistant no longer has this automation. Savings are paused.`,"automations.ha_off":`The Home Assistant automation is turned off. Savings are paused.`,"automations.remove":`Stop tracking`,"automations.remove_confirm":`Stop tracking the automation for {name}? The Home Assistant automation itself stays.`,"automations.added":`Automation added and tracking started.`,"automations.add_failed":`Home Assistant refused the direct add. Copy the automation below to add it yourself.`,"overview.profiles_summary":`{online} of {total} devices online`,"tariff.summary_line":`{tier} · {rate}`,"tariff.source_thermalaccountant":`ThermalAccountant`,"category.title":`Category and heat`,"category.none":`No category`,"category.intro":`Optional. Pick the kind of device to record its energy behavior and whether it can heat the room. This metadata is used on the house map and by the thermal model. It does not change the energy total.`,"category.select":`Device category`,"category.heat_source":`Potential heat source`,"category.profiles_line":`Energy profile: {energy}. Heat profile: {heat}.`,"category.parameters":`Category parameters`,"category.entities":`Entities for this category`,"category.entity_placeholder":`Start typing to search an entity`,"sync.title":`Shared configuration sync`,"sync.intro":`Synchronize the shared tariff definition and gas source definitions with ThermalAccountant. Meter readings, accumulated energy and settled costs are never synchronized.`,"sync.enabled":`Sync shared definitions with ThermalAccountant`,"sync.status":`Peer: {peer}. Protocol version {protocol}. Pending operations: {pending}.`,"sync.no_blocks":`No shared blocks captured yet.`,"sync.conflict":`Conflict`,"sync.pending":`Pending`,"sync.synced":`Synced`,"sync.conflict_hint":`Both sides changed this block. Choose the value to keep; only this block stays locked until resolved.`,"sync.use_local":`Use local value`,"sync.use_peer":`Use {origin}: {value}`,"sync.summary_pending":`{pending} pending change(s)`,"sync.summary_on":`Synced with {peer}`,"sync.summary_off":`Off`}};function oo(e,t,n=`en`){let r=(ao[n]??ao[n.split(`-`)[0]]??ao.en)[e]??ao.en[e]??e;if(t)for(let[e,n]of Object.entries(t))r=r.replaceAll(`{${e}}`,String(n));return r}function so(e){return e?.language?e.language:typeof navigator<`u`&&navigator.language?navigator.language:`en`}function co(e){let t=so(e);return(e,n)=>oo(e,n,t)}function X(e){return e&&typeof e==`object`&&!Array.isArray(e)?e:{}}function Z(e){return typeof e==`number`&&Number.isFinite(e)?e:null}function Q(e){return Array.isArray(e)?e:[]}function lo(e,t){if(!e||Object.keys(e).length===0)return[];let n=X(e.history),r=[],i=Z(e.valid_sample_count)??Z(e.sample_count)??`-`,a=Z(e.sample_count)??Z(n.requested_windows)??`-`;if(r.push(t(`diagnostics.samples`,{valid:String(i),total:String(a),excluded:Y(n.excluded_windows??{})})),`background_w`in e){let n=Z(e.background_w);r.push(t(`diagnostics.background`,{value:n===null?t(`diagnostics.background_unknown`):`${G(n,2)} W`,coordinate:Y(e.baseline_coordinate??{})}))}let o=X(e.fit_error);Object.keys(o).length>0&&r.push(t(`diagnostics.fit_error`,{rmse:G(o.rmse_w,2),mae:G(o.mae_w,2),r2:o.r2===null||o.r2===void 0?`-`:G(o.r2,3)}));let s=X(e.holdout_error);Object.keys(s).length>0&&r.push(t(`diagnostics.holdout_error`,{rmse:G(s.rmse_w,2),mae:G(s.mae_w,2)}));let c=X(e.collinearity);Object.keys(c).length>0&&r.push(t(`diagnostics.collinearity`,{corr:G(c.max_abs_correlation,3),rank:String(c.rank??`-`),observed:String(c.observed_cell_count??`-`),deficient:String(c.rank_deficient??!1)}));let l=Q(e.confounded_axes);if(l.length>0){let e=l.map(e=>{let t=X(e);return(Q(t.labels).length?Q(t.labels):Q(t.axes)).join(` / `)}).join(`; `);r.push(t(`diagnostics.confounded_axes`,{pairs:e}))}let u=X(e.unobserved_levels);Object.keys(u).length>0&&r.push(t(`diagnostics.unobserved_levels`,{levels:Y(u)}));let d=Q(X(e.excitation).unobserved_cells);d.length>0&&r.push(t(`diagnostics.unobserved_cells`,{count:d.length}));let f=Q(e.context_terms);if(f.length>0){let e=f.map(e=>{let t=X(e);return`${String(t.name)} ${G(t.coefficient_raw_w,3)} W/unit`}).join(`, `);r.push(t(`diagnostics.context_terms`,{terms:e}))}let p=Q(e.dropped_context_terms);if(p.length>0){let e=p.map(e=>{let t=X(e);return`${String(t.name)} (${String(t.reason)})`}).join(`, `);r.push(t(`diagnostics.dropped_context_terms`,{terms:e}))}let m=X(e.measurement_comparison),h=Z(m.count)??0;h>0&&r.push(t(`diagnostics.measurement_comparison`,{count:h,difference:G(m.max_abs_difference_w,2)}));let g=Z(e.outliers_downweighted)??0;return g>0&&r.push(t(`diagnostics.outliers`,{count:g})),e.proposed_cell_count!==void 0&&r.push(t(`diagnostics.proposed_cells`,{count:String(e.proposed_cell_count)})),r}function uo(e,t){if(!e||Object.keys(e).length===0)return[];let n=[];e.current_generation!==void 0&&n.push(t(`diagnostics.generation`,{generation:String(e.current_generation)})),(e.model_version!==void 0||e.contract_version!==void 0)&&n.push(t(`diagnostics.model_contract`,{model:String(e.model_version??`?`),contract:String(e.contract_version??`?`)})),e.observed_scale_ratio!==void 0&&n.push(t(`diagnostics.observed_scale`,{ratio:G(e.observed_scale_ratio,4)}));let r=Q(e.achievable_ratio_range);r.length===2&&n.push(t(`diagnostics.achievable_range`,{low:G(r[0],4),high:G(r[1],4)})),e.current_parameters!==void 0&&n.push(t(`diagnostics.current_parameters`,{parameters:Y(e.current_parameters)})),e.pre_shrink_parameters!==void 0&&n.push(t(`diagnostics.pre_shrink`,{parameters:Y(e.pre_shrink_parameters)})),e.proposed_parameters!==void 0&&n.push(t(`diagnostics.proposed_parameters`,{parameters:Y(e.proposed_parameters)})),e.shrinkage!==void 0&&n.push(t(`diagnostics.shrinkage`,{shrinkage:Y(e.shrinkage)})),e.bounds!==void 0&&n.push(t(`diagnostics.bounds`,{bounds:Y(e.bounds)})),e.best_fit_error!==void 0&&e.best_fit_error!==null&&n.push(t(`diagnostics.best_fit_error`,{error:G(e.best_fit_error,4)})),e.optimizer_evaluations!==void 0&&n.push(t(`diagnostics.model_eval`,{count:String(e.optimizer_evaluations)}));let i=X(e.evidence);if(Object.keys(i).length>0){n.push(t(`diagnostics.evidence`,{used:String(i.used_samples??0),total:String(i.total_samples??0),excluded:Y(i.excluded_samples??{})})),i.period_start&&n.push(t(`diagnostics.period`,{start:String(i.period_start),end:String(i.period_end??``)}));let e=X(i.conditions);e.modes&&n.push(t(`diagnostics.modes`,{modes:Y(e.modes),confidence:Y(e.confidence??{})})),e.predicted_power_w&&n.push(t(`diagnostics.predicted_observed`,{pred_min:G(X(e.predicted_power_w).min,1),pred_max:G(X(e.predicted_power_w).max,1),obs_min:e.observed_power_w?G(X(e.observed_power_w).min,1):t(`diagnostics.observed_missing`),obs_max:e.observed_power_w?G(X(e.observed_power_w).max,1):t(`diagnostics.observed_missing`)})),e.part_load&&n.push(t(`diagnostics.part_load`,{pl_min:G(X(e.part_load).min,3),pl_max:G(X(e.part_load).max,3),del_min:e.delivered_w?G(X(e.delivered_w).min,1):t(`diagnostics.observed_missing`),del_max:e.delivered_w?G(X(e.delivered_w).max,1):t(`diagnostics.observed_missing`)}))}return typeof e.certainty_note==`string`&&n.push(e.certainty_note),n}var es=256,ts=1024,ns=[`tou_rate_entity`,`tou_period_entity`,`tou_next_change_entity`,`tou_next_rate_entity`,`tou_next_period_entity`],rs=[`tou_period_aliases`,`tou_rate_windows`,`tou_flag_entities`,`tou_calendar_entities`,`tou_extra_tiers`],$=class extends P{constructor(...e){super(...e),this.tab=`overview`,this.view=`list`,this.profiles=[],this.providers=[],this.categories=[],this.settings={reference_power_entity:``,reference_energy_entity:``,tariff_reuse_thermalaccountant:!1},this.tariff=null,this.configSync=null,this.overview=null,this.automationData={proposals:[],automations:[],savings:{lifetime_saved_kwh:0,lifetime_saved_cost:0,projected_annual_kwh:null,projected_annual_cost:null,active_automations:0,confidence:{verified:0,estimated:0,collecting:0}}},this.scanningAutomations=!1,this.automationBusyId=null,this.automationFallback=null,this.tariffJsonText={tou_period_aliases:`{}`,tou_rate_windows:`[]`,tou_flag_entities:`{}`,tou_calendar_entities:`[]`,tou_extra_tiers:`[]`},this.tariffThresholdText={tou_peak_threshold:``,tou_mid_threshold:``,tou_ultra_threshold:``},this.reference=null,this.residual=null,this.reconcileStart=ro(1),this.reconcileEnd=ro(0),this.reconcileReport=null,this.trainStart=ro(7),this.trainEnd=ro(0),this.trainWindow=`300`,this.trainingResult=null,this.trainBusy=!1,this.proposals=[],this.calibrationInfo=null,this.calibrationProposals=[],this.calibrationResult=null,this.calibrationBusy=!1,this.loading=!0,this.busy=!1,this.error=null,this.message=null,this.draft=null,this.cells={},this.validation=null,this.preview=null,this.revisions=[],this.revisionView=null,this.generationHistory=[],this.profileMeta=null,this._suggestionCache={at:0,byPurpose:new Map},this._loaded=!1,this._refreshing=!1,this._refreshQueued=!1}static{this.styles=[lr,ur]}get hass(){return this._hass}set hass(e){let t=this._hass===void 0&&e!==void 0;this._hass=e,t&&!this._loaded&&(this._loaded=!0,this._loadAll()),this._bindConnectionReady(),this.requestUpdate()}connectedCallback(){super.connectedCallback(),this._bindConnectionReady(),this._boundPopState||(this._boundPopState=()=>{this.tab=this._tabFromLocation()},window.addEventListener(`popstate`,this._boundPopState)),this.tab=this._tabFromLocation(),this._boundVisibilityHandler||(this._boundVisibilityHandler=()=>{document.hidden||(this.isConnected?this._refreshOnVisible():window.location.reload())},document.addEventListener(`visibilitychange`,this._boundVisibilityHandler))}disconnectedCallback(){super.disconnectedCallback(),this._stopTimers(),this._boundConnectionReady&&=(this._hass?.connection?.removeEventListener(`ready`,this._boundConnectionReady),void 0),this._boundPopState&&=(window.removeEventListener(`popstate`,this._boundPopState),void 0)}_tabFromLocation(){let e=window.location.pathname.replace(/\/$/,``).match(/\/energyaccountant(?:\/([a-z]+))?$/)?.[1];return e&&[`overview`,`loads`,`automations`,`map`,`settings`].includes(e)?e:`overview`}_navigate(e){this.view===`edit`&&this._leaveEditor(),this.tab=e;let t=e===`overview`?`/energyaccountant`:`/energyaccountant/${e}`;window.location.pathname!==t&&window.history.pushState(null,``,t),this._refreshTab()}_bindConnectionReady(){!this._boundConnectionReady&&this._hass?.connection&&(this._boundConnectionReady=()=>{this._loaded&&this._loadAll(!1),this.requestUpdate()},this._hass.connection.addEventListener(`ready`,this._boundConnectionReady))}_refreshOnVisible(){!this._loaded||!this._hass||(this.view===`list`?this._loadAll(!1):this.draft&&this._refreshDraft()),this.requestUpdate()}get t(){return co(this._hass)}_reasonLabel(e,t){if(!e)return t(`common.unknown`);let n=`reason.${e}`,r=t(n);return r===n?e:r}_errorText(e){return e instanceof Error||e&&typeof e==`object`&&`message`in e&&typeof e.message==`string`?e.message:String(e)}_stopTimers(){this._previewTimer!==void 0&&(window.clearInterval(this._previewTimer),this._previewTimer=void 0),this._refreshTimer!==void 0&&(window.clearTimeout(this._refreshTimer),this._refreshTimer=void 0),this._residualTimer!==void 0&&(window.clearInterval(this._residualTimer),this._residualTimer=void 0)}_startPreviewTimer(){this._stopTimers(),this._previewTimer=window.setInterval(()=>{this.view===`edit`&&this.draft&&this._refreshDraft()},5e3)}_startResidualTimer(){this._residualTimer!==void 0&&window.clearInterval(this._residualTimer),this._residualTimer=this.view===`list`?window.setInterval(()=>{this.view===`list`&&this._refreshLive()},5e3):void 0}_scheduleRefresh(){this._refreshTimer!==void 0&&window.clearTimeout(this._refreshTimer),this._refreshTimer=window.setTimeout(()=>{this._refreshTimer=void 0,this._refreshDraft()},500)}async _ws(e){if(!this._hass)throw Error(`Home Assistant connection is not ready`);return await this._hass.callWS(e)}async _loadAll(e=!0){this._stopTimers(),e&&(this.loading=!0);try{let[e,t,n,r,i,a]=await Promise.all([this._ws({type:`energyaccountant/list_profiles`}),this._ws({type:`energyaccountant/list_providers`}).catch(()=>({providers:[]})),this._ws({type:`energyaccountant/get_settings`}).catch(()=>null),this._ws({type:`energyaccountant/get_overview`}).catch(()=>null),this._ws({type:`energyaccountant/list_automations`}).catch(()=>null),this._ws({type:`energyaccountant/list_categories`}).catch(()=>({library_version:1,categories:[]}))]);this.profiles=e.profiles||[],this.providers=t.providers||[],this.categories=a.categories||[],n&&this._applySettingsResponse(n),r&&(this.overview=r,this.residual=r.residual||this.residual),i&&(this.automationData=i),this.error=null}catch(e){this.error=this._errorText(e)}this.loading=!1,this._startResidualTimer()}_applySettingsResponse(e){let t=e.settings||{};this.settings={...t,reference_power_entity:typeof t.reference_power_entity==`string`?t.reference_power_entity:``,reference_energy_entity:typeof t.reference_energy_entity==`string`?t.reference_energy_entity:``,tariff_reuse_thermalaccountant:!!t.tariff_reuse_thermalaccountant},this.tariff=e.tariff||null,this.configSync=e.config_sync||null,this.reference=e.reference||null,this.residual=e.residual||null,this._syncTariffTextFromConfig()}_visibleTariffConfig(){return this.settings.tariff_reuse_thermalaccountant&&this.tariff?.config?this.tariff.config:this.settings}_syncTariffTextFromConfig(){let e=this._visibleTariffConfig();for(let t of rs){let n=e[t],r=t===`tou_period_aliases`||t===`tou_flag_entities`?{}:[];this.tariffJsonText={...this.tariffJsonText,[t]:JSON.stringify(n??r,null,2)}}for(let t of[`tou_peak_threshold`,`tou_mid_threshold`,`tou_ultra_threshold`]){let n=e[t];this.tariffThresholdText={...this.tariffThresholdText,[t]:typeof n==`number`&&Number.isFinite(n)?String(n):``}}}async _refreshTab(){try{this.tab===`overview`?this.overview=await this._ws({type:`energyaccountant/get_overview`}):this.tab===`automations`?this.automationData=await this._ws({type:`energyaccountant/list_automations`}):this.tab===`settings`&&this._applySettingsResponse(await this._ws({type:`energyaccountant/get_settings`}))}catch(e){this.error=this._errorText(e)}}async _refreshLive(){if(this.view===`list`)try{let[e,t]=await Promise.all([this._ws({type:`energyaccountant/list_profiles`}),this._ws({type:`energyaccountant/get_settings`})]);if(this.view!==`list`)return;if(this.profiles=e.profiles||[],this.reference=t.reference||null,this.residual=t.residual||null,this.tab===`overview`){let e=await this._ws({type:`energyaccountant/get_overview`});if(this.view!==`list`)return;this.overview=e}else if(this.tab===`automations`){let e=await this._ws({type:`energyaccountant/list_automations`});if(this.view!==`list`)return;this.automationData=e}else this.tab===`settings`&&(this.configSync=t.config_sync||this.configSync,this.settings.tariff_reuse_thermalaccountant||(this.tariff=t.tariff||this.tariff))}catch{}}async _refreshProviders(){try{let[e,t]=await Promise.all([this._ws({type:`energyaccountant/list_providers`}),this._ws({type:`energyaccountant/get_settings`})]);this.providers=e.providers||[],this.reference=t.reference||null,this.residual=t.residual||null,this.error=null}catch(e){this.error=this._errorText(e)}}async _refreshDraft(){if(this.view!==`edit`||!this.draft)return;if(this._refreshing){this._refreshQueued=!0;return}this._refreshing=!0;let e=this.draft,t=ca(e,this.cells),n=e.type||`table`,r=null,i=null;try{let e=[this._ws({type:`energyaccountant/validate_profile`,config:t,profile_type:n})];n===`table`&&e.push(this._ws({type:`energyaccountant/preview_profile`,config:t,profile_type:n}));let a=await Promise.all(e);r=a[0],i=n===`table`?a[1]:{available:!1,power_w:null,reason:`not_applicable`,unavailable_axes:[],missing_corners:[],resolved:{}}}catch(e){i={available:!1,power_w:null,reason:`error`,error:this._errorText(e),unavailable_axes:[],missing_corners:[],resolved:{}}}this._refreshing=!1,this.view===`edit`&&this.draft===e&&(JSON.stringify(t)===JSON.stringify(ca(e,this.cells))?(this.validation=r,this.preview=i):this._refreshQueued=!0,this._refreshQueued&&(this._refreshQueued=!1,this._refreshDraft()))}_rebuildGrid(e=!1){let t=this.draft;if(!t)return!1;let n=this.t,r=sa(t.config);if(r.some(e=>e.levels.length===0))return this.cells={},!0;let i=ea(r);return i>ts?(this.error=n(`measurements.grid_too_large`,{count:i,max:ts}),!1):e&&i>es&&!window.confirm(n(`measurements.confirm_large`,{count:i}))?!1:(this.cells=ta(r,this.cells),!0)}_activateDraft(e,t,n={}){this._stopTimers(),this.draft=e,this.cells=t||{},this.validation=null,this.preview=null,this.revisions=n.revisions||[],this.revisionView=null,this.generationHistory=n.generationHistory||[],this.proposals=n.proposals||[],this.trainingResult=null,this.trainBusy=!1,this.calibrationInfo=n.calibrationInfo||null,this.calibrationProposals=n.calibrationProposals||[],this.calibrationResult=null,this.calibrationBusy=!1,this.profileMeta=n.profileMeta||null,this.error=null,this.message=null,(e.type||`table`)===`table`&&this._rebuildGrid(!1),this.view=`edit`,this._startPreviewTimer(),this._refreshDraft()}_startNewProfile(e=`table`){this._activateDraft(oa(e),{})}_startEstimatorDraft(e,t,n){this._activateDraft(da(e,t,n),{})}_startEdit(e,t,n,r,i){let{draft:a,cells:o}=la(e);this._activateDraft(a,o,{revisions:e.revisions||[],generationHistory:t,proposals:n,profileMeta:e,calibrationInfo:r,calibrationProposals:i})}_leaveEditor(){this._stopTimers(),this.view=`list`,this.tab=`loads`,this.draft=null,this.cells={},this.validation=null,this.preview=null,this.revisionView=null,this.error=null,this.message=null,this._loadAll(!1)}async _openProfile(e,t=null){try{let[n,r,i]=await Promise.all([this._ws({type:`energyaccountant/get_profile`,profile_id:e}),this._ws({type:`energyaccountant/list_proposals`,profile_id:e}).catch(()=>({proposals:[]})),this._ws({type:`energyaccountant/list_calibration_proposals`,profile_id:e}).catch(()=>({proposals:[]}))]);this._startEdit(n.profile,n.generation_history||[],r.proposals||[],n.calibration||null,i.proposals||[]),this.message=t,this.error=null}catch(e){this.error=this._errorText(e)}}async _toggleProfile(e,t){try{if(!(await this._ws({type:`energyaccountant/save_profile`,profile_id:e,enabled:t})).saved){this.error=this.t(`list.toggle_failed`);return}await this._loadAll(!1)}catch(e){this.error=this._errorText(e)}}async _deleteProfile(e,t){if(window.confirm(this.t(`list.delete_confirm`,{name:t})))try{await this._ws({type:`energyaccountant/delete_profile`,profile_id:e}),this.message=this.t(`list.deleted`),await this._loadAll(!1)}catch(e){this.error=this._errorText(e)}}async _saveDraft(){let e=this.draft;if(!e)return;let t=this.t;if(!e.name.trim()){this.error=t(`profile.name_required`);return}for(let e of Object.values(this.cells))if(e.text.trim()!==``&&(e.error||e.readings.length===0)){this.error=t(`profile.cell_invalid`,{coordinate:W(e.coordinate,this._axisLabels())});return}let n=ua(e,ca(e,this.cells));this.busy=!0;try{let e=await this._ws(n);if(this.busy=!1,!e.saved){this.validation={valid:!1,issues:e.issues||[]},this.error=t(`profile.save_blocked`);return}e.profile&&await this._openProfile(e.profile.id,t(`profile.saved`))}catch(e){this.busy=!1,this.error=this._errorText(e)}}async _resetEnergy(){let e=this.draft;if(e?.id&&window.confirm(this.t(`history.reset_confirm`)))try{await this._ws({type:`energyaccountant/reset_energy`,profile_id:e.id}),await this._openProfile(e.id,this.t(`history.reset_done`))}catch(e){this.error=this._errorText(e)}}async _viewRevision(e){let t=this.draft;if(t?.id)try{let n=await this._ws({type:`energyaccountant/get_revision`,profile_id:t.id,revision:e});this.revisionView=n.revision}catch(e){this.error=this._errorText(e)}}async _saveSettings(){let e=this.t;try{let t=await this._ws({type:`energyaccountant/save_settings`,reference_power_entity:(this.settings.reference_power_entity||``).trim()||null,reference_energy_entity:(this.settings.reference_energy_entity||``).trim()||null});this._applySettingsResponse(t),this.message=e(`reference.saved`),this.error=null}catch(e){this.error=this._errorText(e)}}async _setConfigSyncEnabled(e){try{this.configSync=await this._ws({type:`energyaccountant/config_sync/set`,enabled:this._checked(e)}),this.error=null}catch(e){this.error=this._errorText(e)}}async _resolveConfigSync(e,t){try{this.configSync=await this._ws({type:`energyaccountant/config_sync/resolve`,block_id:e,value:t}),this.error=null,await this._refreshTab()}catch(e){this.error=this._errorText(e)}}_renderConfigSync(e){let t=this.configSync;if(!t)return D`<div class="empty-state">${e(`common.unknown`)}</div>`;let n=t.blocks||[];return D`
      <div class="card">
        <div class="muted small-text">${e(`sync.intro`)}</div>
        <div class="row" style="margin: 12px 0">
          <label class="row" style="gap: 8px; cursor: pointer">
            <input
              type="checkbox"
              .checked=${t.enabled}
              @change=${e=>void this._setConfigSyncEnabled(e)}
            />
            <span>${e(`sync.enabled`)}</span>
          </label>
        </div>
        <div class="muted small-text">
          ${e(`sync.status`,{peer:t.peer,protocol:t.protocol_version,pending:t.pending})}
        </div>
        ${n.length===0?D`<div class="empty-state" style="margin-top: 12px">${e(`sync.no_blocks`)}</div>`:D`<div style="margin-top: 12px">
                ${n.map(t=>this._renderConfigSyncBlock(t,e))}
              </div>`}
      </div>
    `}_renderConfigSyncBlock(e,t){let n=e.conflict;return D`
      <div class="proposal-card">
        <div class="row between wrap">
          <strong>${e.block_id}</strong>
          <span class="badge ${n||e.pending?`warn`:`ok`}">
            ${n?t(`sync.conflict`):e.pending?t(`sync.pending`):t(`sync.synced`)}
          </span>
        </div>
        ${n?D`
                <div class="muted small-text" style="margin-top: 6px">
                  ${t(`sync.conflict_hint`)}
                </div>
                <div class="row wrap" style="margin-top: 8px; gap: 8px">
                  <button
                    class="btn secondary small"
                    @click=${()=>void this._resolveConfigSync(e.block_id,n.local_value)}
                  >
                    ${t(`sync.use_local`)}
                  </button>
                  ${n.operations.map(n=>{let r=JSON.stringify(n.value??null);return D`
                      <button
                        class="btn secondary small"
                        title=${r}
                        @click=${()=>void this._resolveConfigSync(e.block_id,n.value)}
                      >
                        ${t(`sync.use_peer`,{origin:n.origin,value:r.length>48?`${r.slice(0,45)}...`:r})}
                      </button>
                    `})}
                </div>
                <div class="snapshot">
                  <pre>${JSON.stringify(n.local_value??null,null,2)}</pre>
                </div>
              `:k}
      </div>
    `}async _runReconcile(){let e=this.t;if(!this.reconcileStart||!this.reconcileEnd){this.error=e(`reconcile.choose_period`);return}let t=io(this.reconcileStart),n=io(this.reconcileEnd);if(Number.isNaN(t.getTime())||Number.isNaN(n.getTime()))this.error=e(`reconcile.invalid_period`);else try{let e=await this._ws({type:`energyaccountant/reconcile_period`,start:t.toISOString(),end:n.toISOString()});this.reconcileReport=e,this.error=null}catch(e){this.error=this._errorText(e)}}async _refreshProposals(e){let t=await this._ws({type:`energyaccountant/list_proposals`,profile_id:e});this.proposals=t.proposals||[]}async _runTrainer(){let e=this.draft,t=this.t;if(!e?.id){this.error=t(`trainer.save_requires_saved`);return}if(!this.trainStart||!this.trainEnd){this.error=t(`trainer.period_invalid`);return}let n=io(this.trainStart),r=io(this.trainEnd);if(Number.isNaN(n.getTime())||Number.isNaN(r.getTime())){this.error=t(`trainer.range_invalid`);return}let i=Number(this.trainWindow||300);if(!Number.isFinite(i)||i<60||i>3600)this.error=t(`trainer.window_invalid`);else{this.trainBusy=!0;try{let t=await this._ws({type:`energyaccountant/train_profile`,profile_id:e.id,start:n.toISOString(),end:r.toISOString(),window_seconds:i});this.trainingResult=t,await this._refreshProposals(e.id),this.trainBusy=!1,this.error=null}catch(e){this.trainBusy=!1,this.error=this._errorText(e)}}}async _approveProposal(e){let t=this.draft;if(t?.id)try{await this._ws({type:`energyaccountant/approve_proposal`,proposal_id:e}),await this._openProfile(t.id,this.t(`trainer.approved_message`))}catch(e){this.error=this._errorText(e)}}async _rejectProposal(e){let t=this.draft;if(t?.id)try{await this._ws({type:`energyaccountant/reject_proposal`,proposal_id:e}),await this._refreshProposals(t.id),this.message=this.t(`trainer.rejected_message`),this.error=null}catch(e){this.error=this._errorText(e)}}async _refreshCalibrationProposals(e){let t=await this._ws({type:`energyaccountant/list_calibration_proposals`,profile_id:e});this.calibrationProposals=t.proposals||[]}async _runCalibration(){let e=this.draft,t=this.t;if(!e?.id)this.error=t(`calibration.requires_saved`);else{this.calibrationBusy=!0;try{let t=await this._ws({type:`energyaccountant/propose_calibration`,profile_id:e.id});this.calibrationResult=t,await this._refreshCalibrationProposals(e.id);let n=await this._ws({type:`energyaccountant/get_profile`,profile_id:e.id});this.calibrationInfo=n.calibration||null,this.calibrationBusy=!1,this.error=null}catch(e){this.calibrationBusy=!1,this.error=this._errorText(e)}}}async _approveCalibrationProposal(e){let t=this.draft;if(t?.id)try{await this._ws({type:`energyaccountant/approve_calibration_proposal`,proposal_id:e}),await this._openProfile(t.id,this.t(`calibration.approved_message`))}catch(e){this.error=this._errorText(e)}}async _rejectCalibrationProposal(e){let t=this.draft;if(t?.id)try{await this._ws({type:`energyaccountant/reject_calibration_proposal`,proposal_id:e}),await this._refreshCalibrationProposals(t.id),this.message=this.t(`calibration.rejected_message`),this.error=null}catch(e){this.error=this._errorText(e)}}_axisLabels(){let e={};for(let t of this.draft?.config.axes||[])e[t.id]=t.label||t.id;return e}_setName(e){this.draft&&(this.draft.name=this._inputValue(e))}_setOrg(e,t){this.draft&&(this.draft.organization[e]=this._inputValue(t))}_setEnabled(e){this.draft&&(this.draft.enabled=this._checked(e))}_selectedCategory(){let e=this.draft?.category?.id;return e?this.categories.find(t=>t.id===e):void 0}_setCategoryId(e){if(!this.draft)return;let t=this._inputValue(e).trim(),n=t?this.categories.find(e=>e.id===t):void 0;if(!n){this.draft.category={id:``,params:{},entities:{}},this.requestUpdate();return}let r=this.draft.category,i={};for(let[e,a]of Object.entries(n.parameters))i[e]=r.id===t&&r.params[e]!==void 0?r.params[e]:String(a.default??``);let a={};for(let e of Object.keys(n.entities))a[e]=r.id===t&&r.entities[e]||``;this.draft.category={id:t,params:i,entities:a},this.requestUpdate()}_setCategoryParam(e,t){this.draft&&(this.draft.category.params={...this.draft.category.params,[e]:this._inputValue(t)})}_setCategoryEntity(e,t){this.draft&&(this.draft.category.entities={...this.draft.category.entities,[e]:this._inputValue(t)})}_inputValue(e){return e.detail&&typeof e.detail.value==`string`?e.detail.value:e.currentTarget.value}_entitySuggestions(e){let t=this._hass;if(!t)return[];let n=Date.now();n-this._suggestionCache.at>2e3&&(this._suggestionCache={at:n,byPurpose:new Map});let r=this._suggestionCache.byPurpose.get(e);if(r)return r;let i=ci(t.states||{},e,{entities:t.entities,devices:t.devices,areas:t.areas});return this._suggestionCache.byPurpose.set(e,i),i}_attributeSuggestions(e){let t=(e.source_entity||``).trim();return li(t?this._hass?.states?.[t]:void 0,{numeric:e.kind===`numeric`})}_checked(e){return e.currentTarget.checked}_setAxisField(e,t,n){let r=this.draft?.config.axes[e];r&&(r[t]=this._inputValue(n),this._scheduleRefresh())}_setAxisKind(e,t){let n=this.draft?.config.axes[e];n&&(n.kind=this._inputValue(t),n.kind===`numeric`&&(n.levels=n.levels.map(e=>{let t=Number(e);return e.trim()!==``&&Number.isFinite(t)?String(t):`0`})),this._rebuildGrid(!0),this._scheduleRefresh())}_setLevelInput(e,t,n){let r=this.draft?.config.axes[e];r&&r.levels[t]!==void 0&&(r.levels[t]=this._inputValue(n))}_levelCommitted(e,t,n){this._setLevelInput(e,t,n),this._rebuildGrid(!0),this._scheduleRefresh()}_addLevel(e){let t=this.draft?.config.axes[e];t&&(t.levels.push(``),this.requestUpdate())}_removeLevel(e,t){let n=this.draft?.config.axes[e];n&&n.levels.splice(t,1),this._rebuildGrid(!0),this._scheduleRefresh()}_addAxis(){let e=this.draft;e&&(e.config.axes.length>=4?this.error=this.t(`axes.max_axes`):(e.config.axes=[...e.config.axes,ia(`categorical`)],this._rebuildGrid(!0),this._scheduleRefresh()))}_removeAxis(e){let t=this.draft;if(!t)return;t.config.axes=t.config.axes.filter((t,n)=>n!==e);let n=new Set(t.config.axes.map(e=>e.id));t.config.breakdown_axis_id&&!n.has(t.config.breakdown_axis_id)&&(t.config.breakdown_axis_id=null),this._rebuildGrid(!0),this._scheduleRefresh()}_setBreakdown(e){this.draft&&(this.draft.config.breakdown_axis_id=this._inputValue(e)||null,this._scheduleRefresh())}_setCellText(e,t){let n=this.cells[e];if(!n)return;let r=this._inputValue(t),i=ui(r);n.text=r,n.readings=i.readings,n.watts=i.watts,n.error=i.error,this.requestUpdate(),this._scheduleRefresh()}_setDraftConfigField(e,t){this.draft&&(e!==`provider`&&e!==`source_id`||!this.draft.id)&&(this.draft.config[e]=this._inputValue(t),this._scheduleRefresh())}_setMode(e){this.draft&&(this.draft.config.accounting_mode=this._inputValue(e),this.requestUpdate(),this._scheduleRefresh())}_setSettingsField(e,t){this.settings={...this.settings,[e]:this._inputValue(t)}}_setTariffReuse(e){this.settings={...this.settings,tariff_reuse_thermalaccountant:this._checked(e)},this._syncTariffTextFromConfig()}_setTariffTextField(e,t){this.settings={...this.settings,[e]:this._inputValue(t)}}_setTariffBoolField(e,t){this.settings={...this.settings,[e]:this._checked(t)}}_setTariffThresholdField(e,t){this.tariffThresholdText={...this.tariffThresholdText,[e]:this._inputValue(t)}}_setTariffJsonField(e,t){this.tariffJsonText={...this.tariffJsonText,[e]:this._inputValue(t)}}_tariffPayload(){let e=this.t,t={tou_enabled:!!this.settings.tou_enabled,tou_tier_source:String(this.settings.tou_tier_source||`auto`),tou_lookahead:String(this.settings.tou_lookahead||`auto`),tou_next_change_tier:this.settings.tou_next_change_tier||null};for(let e of ns){let n=this.settings[e];t[e]=typeof n==`string`&&n.trim()?n.trim():null}for(let n of[`tou_peak_threshold`,`tou_mid_threshold`,`tou_ultra_threshold`]){let r=(this.tariffThresholdText[n]||``).trim();if(r===``)t[n]=null;else{let i=Number(r);if(!Number.isFinite(i))throw Error(e(`tariff.invalid_threshold`));t[n]=i}}for(let n of rs){let r=(this.tariffJsonText[n]||``).trim()||`{}`;try{t[n]=JSON.parse(r)}catch{throw Error(e(`tariff.invalid_json`,{field:n}))}}return t}async _saveTariffSettings(){let e=this.t;try{let t=!!this.settings.tariff_reuse_thermalaccountant,n={type:`energyaccountant/save_settings`,tariff_reuse_thermalaccountant:t};t||(n.tariff=this._tariffPayload());let r=await this._ws(n);this._applySettingsResponse(r),this.message=e(`tariff.saved`),this.error=null}catch(e){this.error=this._errorText(e)}}async _scanAutomations(){this.scanningAutomations=!0;try{this.automationData=await this._ws({type:`energyaccountant/scan_automations`}),this.error=null}catch(e){this.error=this._errorText(e)}this.scanningAutomations=!1}async _approveAutomation(e){if(!this._hass)return;let t=this.t;this.automationBusyId=e.id,this.automationFallback=null;let n=null;try{n=await this._ws({type:`energyaccountant/approve_automation`,proposal_id:e.id}),await this._hass.callApi(`POST`,`config/automation/config/${n.automation_id}`,n.config),await this._ws({type:`energyaccountant/confirm_automation`,proposal_id:e.id,automation_id:n.automation_id}),this.message=t(`automations.added`),this.error=null}catch(r){let i=this._errorText(r);n?(await this._ws({type:`energyaccountant/cancel_automation_add`,proposal_id:e.id}).catch(()=>void 0),this.automationFallback={id:n.automation_id,config:n.config,error:i},this.error=t(`automations.add_failed`)):this.error=i}this.automationBusyId=null;try{this.automationData=await this._ws({type:`energyaccountant/list_automations`})}catch{}}async _dismissAutomation(e){try{this.automationData=await this._ws({type:`energyaccountant/dismiss_automation`,proposal_id:e}),this.error=null}catch(e){this.error=this._errorText(e)}}async _deleteAutomation(e){if(window.confirm(this.t(`automations.remove_confirm`,{name:e.profile_name})))try{this.automationData=await this._ws({type:`energyaccountant/delete_automation`,automation_id:e.id}),this.error=null}catch(e){this.error=this._errorText(e)}}_setReconcileStart(e){this.reconcileStart=this._inputValue(e)}_setReconcileEnd(e){this.reconcileEnd=this._inputValue(e)}_setTrainStart(e){this.trainStart=this._inputValue(e)}_setTrainEnd(e){this.trainEnd=this._inputValue(e)}_setTrainWindow(e){this.trainWindow=this._inputValue(e)}render(){let e=this.t;return D`
      <div class="wrap">
        <header class="header">
          <div>
            <h1>${e(`panel.title`)}</h1>
            <div class="muted">${e(`panel.subtitle`)}</div>
          </div>
        </header>
        ${this._renderBanners(e)}
        ${this.view===`edit`?this._renderEditor(e):D`${this._renderTabs(e)}${this._renderTab(e)}`}
      </div>
    `}_collapsible(e,t,n={}){return D`
      <details class="card section-collapse" ?open=${n.open??!1}>
        <summary class="section-summary">
          <span class="section-title">
            ${n.icon?D`<ha-icon icon=${n.icon}></ha-icon>`:k}${e}
          </span>
          ${n.summary?D`<span class="muted small-text section-summary-text">${n.summary}</span>`:k}
        </summary>
        <div class="section-collapse-body">${t}</div>
      </details>
    `}_renderTabs(e){let t=[{id:`overview`,label:e(`tab.overview`)},{id:`loads`,label:e(`tab.loads`)},{id:`automations`,label:e(`tab.automations`)},{id:`settings`,label:e(`tab.settings`)}];return D`
      <nav class="tabs" role="tablist" aria-label=${e(`panel.title`)}>
        ${t.map(e=>D`
            <button
              class="tab"
              role="tab"
              aria-current=${this.tab===e.id?`page`:k}
              @click=${()=>this._navigate(e.id)}
            >
              ${e.label}
            </button>
          `)}
      </nav>
    `}_renderTab(e){switch(this.tab){case`overview`:return this._renderOverviewTab(e);case`automations`:return this._renderAutomationsTab(e);case`settings`:return this._renderSettingsTab(e);default:return this._renderList(e)}}_formatMoney(e,t){if(e==null||!Number.isFinite(e))return`-`;if(t)try{return new Intl.NumberFormat(this._hass?.language||`en`,{style:`currency`,currency:t,maximumFractionDigits:2}).format(e)}catch{}return G(e,2)}_tierLabel(e,t){if(!e)return`-`;let n=`tariff.tier.${e}`,r=t(n);return r===n?e:r}_renderTariffLive(e,t){if(!t||!t.enabled)return D`<div class="empty-state">${e(`tariff.not_enabled`)}</div>`;if(!t.available)return D`<div class="empty-state">${e(`tariff.unavailable`)}</div>`;let n=t.rate===null?`-`:`${G(t.rate,3)} ${t.rate_unit||``}`.trim();return D`
      <div class="stats">
        <div>
          <span class="stat-label">${e(`tariff.current_tier`)}</span>
          <span class="stat-value">${this._tierLabel(t.tier,e)}</span>
        </div>
        <div>
          <span class="stat-label">${e(`tariff.current_rate`)}</span>
          <span class="stat-value">${n}</span>
        </div>
        <div>
          <span class="stat-label">${e(`tariff.next_change`)}</span>
          <span class="stat-value">
            ${t.next_change?`${new Date(t.next_change*1e3).toLocaleTimeString([],{hour:`2-digit`,minute:`2-digit`})}${t.next_tier?` (${this._tierLabel(t.next_tier,e)})`:``}`:`-`}
          </span>
        </div>
      </div>
      ${t.stale?D`<div class="muted">${e(`tariff.stale`)}</div>`:k}
    `}_renderSavingsHeader(e,t,n){let r=e.confidence||{verified:0,estimated:0,collecting:0};return D`
      <div class="card">
        <div class="row between wrap">
          <h2><ha-icon icon="mdi:piggy-bank-outline"></ha-icon>${n(`savings.title`)}</h2>
          <span class="muted small-text">${n(`savings.subtitle`)}</span>
        </div>
        <div class="savings-header">
          <div class="savings-metric">
            <span class="stat-label">${n(`savings.lifetime`)}</span>
            <span class="savings-value">
              ${this._formatMoney(e.lifetime_saved_cost,t)}
            </span>
            <span class="muted small-text"> ${q(e.lifetime_saved_kwh,2)} </span>
          </div>
          <div class="savings-metric">
            <span class="stat-label">${n(`savings.projected`)}</span>
            <span class="savings-value">
              ${this._formatMoney(e.projected_annual_cost,t)}
            </span>
            <span class="muted small-text">
              ${e.projected_annual_kwh===null?n(`savings.no_projection`):q(e.projected_annual_kwh,2)}
            </span>
          </div>
          <div class="savings-metric">
            <span class="stat-label">${n(`savings.active`)}</span>
            <span class="savings-value">${e.active_automations}</span>
            <span class="muted small-text">
              ${n(`savings.confidence_line`,{verified:r.verified,estimated:r.estimated,collecting:r.collecting})}
            </span>
          </div>
        </div>
      </div>
    `}_renderOverviewTab(e){let t=this.overview,n=t?.currency||this.tariff?.currency||null;if(!t)return D`<div class="card empty-state">${e(`panel.loading`)}</div>`;let r=t.tariff||this.tariff?.live,i=t.residual||this.residual;return D`
      ${this._renderSavingsHeader(t.savings,n,e)}
      <div class="card">
        <h2>${e(`overview.energy`)}</h2>
        <div class="stats">
          <div>
            <span class="stat-label">${e(`overview.power_now`)}</span>
            <span class="stat-value">${K(t.power_w,2)}</span>
          </div>
          <div>
            <span class="stat-label">${e(`overview.accounted_energy`)}</span>
            <span class="stat-value">${q(t.energy_kwh,2)}</span>
          </div>
          <div>
            <span class="stat-label">${e(`overview.unaccounted`)}</span>
            <span class="stat-value">${K(i?.residual_power_w??null,2)}</span>
          </div>
          <div>
            <span class="stat-label">${e(`overview.profiles`)}</span>
            <span class="stat-value">
              ${t.available_profiles} / ${t.enabled_profiles}
            </span>
          </div>
        </div>
      </div>
      <div class="card">
        <h2><ha-icon icon="mdi:cash-clock"></ha-icon>${e(`tariff.title`)}</h2>
        ${this._renderTariffLive(e,r)}
      </div>
      ${this._collapsible(e(`overview.profiles_title`),D`<div class="card">
          ${t.profiles.length===0?D`<div class="empty-state">${e(`list.no_profiles`)}</div>`:D`
                  <div class="table-wrap">
                    <table class="grid-table">
                      <thead>
                        <tr>
                          <th>${e(`overview.profile`)}</th>
                          <th>${e(`list.power`)}</th>
                          <th>${e(`list.energy`)}</th>
                          <th>${e(`overview.state`)}</th>
                        </tr>
                      </thead>
                      <tbody>
                        ${z(t.profiles,e=>e.id,t=>D`
                            <tr>
                              <td>${t.name}</td>
                              <td>${t.power_w===null?`-`:K(t.power_w,2)}</td>
                              <td>${q(t.energy_kwh,2)}</td>
                              <td>
                                ${t.enabled?t.automation_id?D`<span class="badge ok"
                                          >${e(`overview.automation`)}</span
                                        >`:t.available?D`<span class="badge ok"
                                            >${e(`status.complete`)}</span
                                          >`:D`<span class="badge warn"
                                            >${this._reasonLabel(t.reason,e)}</span
                                          >`:D`<span class="badge">${e(`list.disabled`)}</span>`}
                              </td>
                            </tr>
                          `)}
                      </tbody>
                    </table>
                  </div>
                `}
        </div>`,{summary:e(`overview.profiles_summary`,{online:t.available_profiles,total:t.enabled_profiles}),icon:`mdi:devices`})}
      <div class="card">
        <h2>${e(`reference.title`)}</h2>
        ${this._renderResidual(e)}
      </div>
      ${this._collapsible(e(`reconcile.title`),D`<div class="card">
          <div class="muted small-text">${e(`reconcile.intro`)}</div>
          <div class="form-grid" style="margin-top: 12px">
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
        </div>`,{icon:`mdi:chart-timeline-variant`})}
    `}_renderAutomationsTab(e){let t=this.automationData,n=t.proposals.filter(e=>e.status===`proposed`),r=t.automations||[],i=this.tariff?.currency||null,a=this.automationFallback;return D`
      ${this._renderSavingsHeader(t.savings,i,e)}
      <div class="row between toolbar">
        <div class="muted small-text">${e(`automations.intro`)}</div>
        <button
          class="btn secondary"
          ?disabled=${this.scanningAutomations}
          @click=${()=>void this._scanAutomations()}
        >
          <ha-icon icon="mdi:lightbulb-on-outline"></ha-icon>
          ${this.scanningAutomations?e(`automations.scanning`):e(`automations.scan`)}
        </button>
      </div>
      ${a?D`
              <div class="card">
                <h2>${e(`automations.manual_add`)}</h2>
                <div class="banner error">${a.error}</div>
                <div class="muted small-text">${e(`automations.manual_add_help`)}</div>
                <div class="snapshot">
                  <pre>${JSON.stringify({id:a.id,...a.config},null,2)}</pre>
                </div>
                <button
                  class="btn secondary small"
                  @click=${()=>{this.automationFallback=null}}
                >
                  ${e(`common.dismiss`)}
                </button>
              </div>
            `:k}
      <div class="card">
        <h2>${e(`automations.suggestions`)}</h2>
        ${n.length===0?D`<div class="empty-state">${e(`automations.no_suggestions`)}</div>`:n.map(t=>this._renderAutomationProposal(t,e))}
      </div>
      <div class="card">
        <h2>${e(`automations.added_title`)}</h2>
        ${r.length===0?D`<div class="empty-state">${e(`automations.none_added`)}</div>`:r.map(t=>this._renderAutomationRecord(t,e))}
      </div>
    `}_renderAutomationProposal(e,t){let n=e.evidence,r=this.automationBusyId===e.id;return D`
      <div class="proposal-card">
        <div class="row between wrap">
          <strong>${e.title}</strong>
          <div class="actions">
            <button
              class="btn small"
              ?disabled=${r}
              @click=${()=>void this._approveAutomation(e)}
            >
              <ha-icon icon="mdi:plus-circle-outline"></ha-icon>
              ${t(r?`common.saving`:`automations.add`)}
            </button>
            <button
              class="btn secondary small"
              ?disabled=${r}
              @click=${()=>void this._dismissAutomation(e.id)}
            >
              ${t(`common.dismiss`)}
            </button>
          </div>
        </div>
        <div class="muted" style="margin: 6px 0">${e.summary}</div>
        <div class="savings-line">
          ${t(`automations.evidence`,{watts:G(n.baseline_w,1),source:n.source_entity,target:n.target_entity,minutes:n.trigger_minutes,level:n.level})}
        </div>
      </div>
    `}_renderAutomationRecord(e,t){let n=e.savings,r=e.ha_automation,i=n.currency||this.tariff?.currency||null,a=`automations.confidence.${e.confidence}`;return D`
      <div class="proposal-card">
        <div class="row between wrap">
          <div>
            <strong>${e.profile_name||e.name}</strong>
            <span class="badge ${e.confidence===`verified`?`ok`:`warn`}">
              ${t(a)}
            </span>
            <div class="savings-line">
              ${t(`automations.saved_line`,{cost:this._formatMoney(n.saved_cost,i),energy:q(n.saved_kwh,2)})}
            </div>
            <div class="savings-line">
              ${t(`automations.projected_line`,{cost:this._formatMoney(n.projected_cost,i)})}
              · ${t(`automations.days_line`,{days:n.days})}
            </div>
            ${r&&!r.found?D`<div class="muted small-text">${t(`automations.ha_missing`)}</div>`:r&&r.state!==`on`?D`<div class="muted small-text">${t(`automations.ha_off`)}</div>`:k}
          </div>
          <div class="actions">
            <button class="btn secondary small" @click=${()=>void this._deleteAutomation(e)}>
              ${t(`automations.remove`)}
            </button>
          </div>
        </div>
      </div>
    `}_tariffFieldValue(e){return this._visibleTariffConfig()[e]}_renderTariffFieldText(e,t,n,r,i=``){let a=this._tariffFieldValue(e),o=typeof a==`string`?a:``;return D`
      <label class="field ${n?`disabled-field`:``}">
        <span>${t}</span>
        <input
          class="input"
          ?disabled=${n}
          placeholder=${i}
          .value=${n?o:String(this.settings[e]??o??``)}
          @input=${t=>this._setTariffTextField(e,t)}
        />
      </label>
    `}_renderTariffConfig(e,t){let n=this._visibleTariffConfig(),r=t?!!n.tou_enabled:!!this.settings.tou_enabled,i=String((t?n.tou_tier_source:this.settings.tou_tier_source)||`auto`),a=String((t?n.tou_lookahead:this.settings.tou_lookahead)||`auto`),o=String((t?n.tou_next_change_tier:this.settings.tou_next_change_tier)||``);return D`
      <div class="form-grid">
        <label class="field">
          <span>${e(`tariff.enabled`)}</span>
          <input
            type="checkbox"
            ?checked=${r}
            ?disabled=${t}
            @change=${e=>this._setTariffBoolField(`tou_enabled`,e)}
          />
        </label>
        <label class="field ${t?`disabled-field`:``}">
          <span>${e(`tariff.tier_source`)}</span>
          <select
            class="input"
            ?disabled=${t}
            .value=${i}
            @change=${e=>this._setTariffTextField(`tou_tier_source`,e)}
          >
            ${[`auto`,`period`,`rate`,`flags`].map(e=>D`<option value=${e} ?selected=${i===e}>${e}</option>`)}
          </select>
        </label>
        <label class="field ${t?`disabled-field`:``}">
          <span>${e(`tariff.lookahead`)}</span>
          <select
            class="input"
            ?disabled=${t}
            .value=${a}
            @change=${e=>this._setTariffTextField(`tou_lookahead`,e)}
          >
            ${[`auto`,`calendar`,`next_change_rate`,`next_change`,`none`].map(e=>D`<option value=${e} ?selected=${a===e}>${e}</option>`)}
          </select>
        </label>
        <label class="field ${t?`disabled-field`:``}">
          <span>${e(`tariff.next_tier`)}</span>
          <select
            class="input"
            ?disabled=${t}
            .value=${o}
            @change=${e=>this._setTariffTextField(`tou_next_change_tier`,e)}
          >
            <option value="" ?selected=${o===``}>${e(`common.none`)}</option>
            ${[`peak`,`mid`,`off`,`ultra_low`].map(t=>D`<option value=${t} ?selected=${o===t}>
                  ${this._tierLabel(t,e)}
                </option>`)}
          </select>
        </label>
      </div>
      <div class="form-grid">
        ${this._renderTariffFieldText(`tou_rate_entity`,e(`tariff.rate_entity`),t,e,`sensor.electricity_price`)}
        ${this._renderTariffFieldText(`tou_period_entity`,e(`tariff.period_entity`),t,e,`sensor.tou_period`)}
        ${this._renderTariffFieldText(`tou_next_change_entity`,e(`tariff.next_change_entity`),t,e,`sensor.tou_next_change`)}
        ${this._renderTariffFieldText(`tou_next_rate_entity`,e(`tariff.next_rate_entity`),t,e,`sensor.tou_next_price`)}
        ${this._renderTariffFieldText(`tou_next_period_entity`,e(`tariff.next_period_entity`),t,e,`sensor.tou_next_period`)}
      </div>
      <h3>${e(`tariff.thresholds`)}</h3>
      <div class="form-grid">
        ${[`tou_peak_threshold`,`tou_mid_threshold`,`tou_ultra_threshold`].map(r=>{let i=n[r],a=typeof i==`number`&&Number.isFinite(i)?String(i):t?``:this.tariffThresholdText[r]||``;return D`
            <label class="field ${t?`disabled-field`:``}">
              <span>${e(`tariff.${r}`)}</span>
              <input
                class="input"
                type="number"
                step="0.001"
                ?disabled=${t}
                .value=${a}
                @input=${e=>this._setTariffThresholdField(r,e)}
              />
            </label>
          `})}
      </div>
      <details class="subsection">
        <summary class="section-summary">
          <span class="section-title">${e(`tariff.advanced`)}</span>
        </summary>
        <div class="section-body">
          ${rs.map(n=>{let r=t?JSON.stringify(this._visibleTariffConfig()[n]??{},null,2):this.tariffJsonText[n];return D`
              <label class="field ${t?`disabled-field`:``}">
                <span>${e(`tariff.${n}`)}</span>
                <textarea
                  class="input"
                  ?disabled=${t}
                  .value=${r}
                  @input=${e=>this._setTariffJsonField(n,e)}
                ></textarea>
              </label>
            `})}
        </div>
      </details>
    `}_renderSettingsTab(e){let t=this.tariff,n=!!this.settings.tariff_reuse_thermalaccountant,r=t?.live,i=`${this.settings.reference_power_entity||`-`} / ${this.settings.reference_energy_entity||`-`}`,a=r&&r.available&&r.rate!==null?`${G(r.rate,3)} ${r.rate_unit||``}`.trim():``,o=e(`tariff.not_enabled`);r?.available?o=e(`tariff.summary_line`,{tier:this._tierLabel(r.tier,e),rate:a}):r?.enabled&&(o=e(`tariff.unavailable`)),n&&(o=`${e(`tariff.source_thermalaccountant`)}: ${o}`);let s=D`
      <div class="card">
        <div class="muted small-text">${e(`reference.intro`)}</div>
        <div class="form-grid" style="margin-top: 12px">
          <label class="field">
            <span>${e(`reference.power`)}</span>
            <ea-suggest-input
              .value=${this.settings.reference_power_entity}
              .suggestions=${this._entitySuggestions(`power`)}
              emptyMessage=${e(`entities.no_matches`)}
              placeholder=${e(`reference.power_placeholder`)}
              @value-changed=${e=>this._setSettingsField(`reference_power_entity`,e)}
            ></ea-suggest-input>
            <span class="muted small-text">${e(`reference.power_help`)}</span>
          </label>
          <label class="field">
            <span>${e(`reference.energy`)}</span>
            <ea-suggest-input
              .value=${this.settings.reference_energy_entity}
              .suggestions=${this._entitySuggestions(`energy`)}
              emptyMessage=${e(`entities.no_matches`)}
              placeholder=${e(`reference.energy_placeholder`)}
              @value-changed=${e=>this._setSettingsField(`reference_energy_entity`,e)}
            ></ea-suggest-input>
            <span class="muted small-text">${e(`reference.energy_help`)}</span>
          </label>
        </div>
        <div class="row" style="margin-top: 12px">
          <button class="btn secondary small" @click=${()=>void this._saveSettings()}>
            <ha-icon icon="mdi:content-save"></ha-icon>${e(`reference.save`)}
          </button>
        </div>
      </div>
    `,c=D`
      <div class="card">
        <div class="muted small-text">${e(`tariff.intro`)}</div>
        <div class="row" style="margin: 12px 0">
          <label class="row" style="gap: 8px; cursor: pointer">
            <input
              type="checkbox"
              .checked=${n}
              @change=${e=>this._setTariffReuse(e)}
            />
            <span>${e(`tariff.reuse_thermalaccountant`)}</span>
          </label>
        </div>
        ${n?t&&t.available?D`<div class="muted small-text" style="margin-bottom: 8px">
                  ${e(`tariff.reuse_active`)}
                  ${t.synced_at?` (${e(`tariff.synced_at`,{time:J(t.synced_at)})})`:``}
                </div>`:D`<div class="banner warn" style="margin-bottom: 8px">
                  ${e(`tariff.reuse_stale`)} ${t?.reason?` (${t.reason})`:``}
                </div>`:k}
        <div class="${n?`readonly-block`:``}">${this._renderTariffConfig(e,n)}</div>
        <div class="row" style="margin-top: 12px; gap: 12px; flex-wrap: wrap">
          <button class="btn secondary small" @click=${()=>void this._saveTariffSettings()}>
            <ha-icon icon="mdi:content-save"></ha-icon>${e(`tariff.save`)}
          </button>
          ${n?D`<a href="/thermalaccountant/settings" class="small-text"
                  >${e(`tariff.edit_in_ta`)}</a
                >`:k}
        </div>
        <div style="margin-top: 12px">${this._renderTariffLive(e,r)}</div>
      </div>
    `;return D`
      ${this._collapsible(e(`reference.title`),s,{summary:i,icon:`mdi:home-lightning-bolt`,open:!this.settings.reference_power_entity&&!this.settings.reference_energy_entity})}
      ${this._collapsible(e(`tariff.title`),c,{summary:o,icon:`mdi:cash-clock`,open:!r?.enabled&&!this.settings.tou_enabled&&!n})}
      ${this._collapsible(e(`sync.title`),this._renderConfigSync(e),{summary:this.configSync?.enabled?this.configSync.pending>0?e(`sync.summary_pending`,{pending:this.configSync.pending}):e(`sync.summary_on`,{peer:this.configSync.peer}):e(`sync.summary_off`),icon:`mdi:sync`})}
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
              ${this.profiles.length===0?D`<div class="card empty-state">${e(`list.no_profiles`)}</div>`:D`${z(this.profiles,e=>e.id,t=>this._renderProfileCard(t,e))}`}
              <div class="card">
                <div class="row between">
                  <h2>${e(`providers.title`)}</h2>
                  <button class="btn secondary small" @click=${()=>void this._refreshProviders()}>
                    <ha-icon icon="mdi:refresh"></ha-icon>${e(`panel.refresh_providers`)}
                  </button>
                </div>
                <div class="muted small-text">${e(`providers.intro`)}</div>
                ${this._renderProviders(e)}
              </div>
            `}
    `}_renderProfileCard(e,t){let n=e.status||{power_w:null,available:!1,reason:null},r;r=e.enabled?n.available?K(n.power_w,2):t(`list.unavailable`,{reason:this._reasonLabel(n.reason,t)}):t(`list.disabled`);let i=`list.type.${e.type||`table`}`,a=e.ownership||{},o=e=>t(e===`owned`?`ownership.owned`:e===`external`?`ownership.external`:`ownership.none`),s=t(`list.ownership_group`,{power:o(a.power),energy:o(a.energy)});return D`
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
              ${t(`list.ownership`,{ownership:s})}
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
            <span class="stat-value">${q(e.energy_kwh,3)}</span>
          </div>
          <div>
            <span class="stat-label">${t(`list.generation`)}</span>
            <span class="stat-value">${e.generation??`-`}</span>
          </div>
        </div>
      </div>
    `}_renderProviders(e){return this.providers.length===0?D`<div class="empty-state">${e(`providers.none`)}</div>`:D`${z(this.providers,e=>e.domain,t=>this._renderProvider(t,e))}`}_renderProvider(e,t){let n=e.available,r=n?t(`providers.available`):t(`providers.unavailable`,{reason:this._reasonLabel(e.reason,t)}),i=e=>{let t=this.profiles.find(t=>t.id===e);return t?t.name:String(e||``)};return D`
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
    `}_renderSource(e,t,n,r){let i=t.available?K(t.power_w,1):r(`providers.no_estimate`,{reason:this._reasonLabel(t.reason,r)}),a=t.missing_inputs?.length?` - ${r(`providers.missing`,{missing:t.missing_inputs.join(`, `)})}`:``,o=t.configured_profile_id?D`<span class="badge"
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
          <span class="stat-value">${K(t.reference_power_w,2)}</span>
        </div>
        <div>
          <span class="stat-label">${e(`reference.label_modeled`)}</span>
          <span class="stat-value">${K(t.modeled_power_w,2)}</span>
        </div>
        <div>
          <span class="stat-label">${e(`reference.label_residual`)}</span>
          <span class="stat-value">${K(t.residual_power_w,2)}</span>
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
    `}_renderReconciliation(e){let t=this.reconcileReport;if(!t)return D`<div class="empty-state">${e(`reconcile.hint`)}</div>`;let n=[];for(let e of[t.reference,...t.profiles||[]])for(let t of e.gaps||[])n.push(`${e.name}: ${J(t.start)} - ${J(t.end)}`);return D`
      <div class="row">
        <span class="badge ${t.complete?`ok`:`warn`}">
          ${t.complete?e(`reconcile.complete`):e(`reconcile.incomplete`)}
        </span>
        <span class="muted">
          ${e(`reconcile.buckets`,{start:J(t.period_start),end:J(t.period_end),count:t.bucket_count})}
        </span>
      </div>
      <div class="stats">
        <div>
          <span class="stat-label">${e(`reconcile.label_reference`)}</span>
          <span class="stat-value">
            ${q(t.reference.total_kwh,3)}
            (${to(t.reference.coverage_ratio)})
          </span>
        </div>
        <div>
          <span class="stat-label">${e(`reconcile.label_modeled`)}</span>
          <span class="stat-value">${q(t.modeled_total_kwh,3)}</span>
        </div>
        <div>
          <span class="stat-label">${e(`reconcile.label_residual`)}</span>
          <span class="stat-value">${q(t.residual_kwh,3)}</span>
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
                  </tr>`:z(t.profiles||[],e=>e.profile_id||e.name,t=>D`
                      <tr>
                        <td>${t.name}</td>
                        <td>${t.entity_id||`-`}</td>
                        <td>${q(t.total_kwh,3)}</td>
                        <td>${to(t.coverage_ratio)}</td>
                        <td>${to(t.share_of_reference)}</td>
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
                ${t.missing_statistics.map(t=>D`<li>
                      ${t.kind===`reference`?e(`reconcile.kind_reference`):e(`reconcile.kind_profile`)}
                      ${t.name} (${t.entity_id||`-`})
                    </li>`)}
              </ul>`:k}
      ${n.length>0?D`<div class="muted small-text">${e(`reconcile.gaps_title`)}</div>
              <ul class="issue-list">
                ${n.slice(0,50).map(e=>D`<li>${e}</li>`)}
              </ul>
              ${n.length>50?D`<div class="muted">
                      ${e(`reconcile.showing_gaps`,{shown:50,total:n.length})}
                    </div>`:k}`:k}
    `}_renderCategorySection(e){let t=this.draft;if(!t)return k;let n=this._selectedCategory(),r=D`
      <div class="card">
        <div class="muted small-text">${e(`category.intro`)}</div>
        <div class="form-grid" style="margin-top: 12px">
          <label class="field">
            <span>${e(`category.select`)}</span>
            <select class="input" @change=${e=>this._setCategoryId(e)}>
              <option value="" ?selected=${!t.category.id}>${e(`category.none`)}</option>
              ${this.categories.map(e=>D`
                  <option value=${e.id} ?selected=${t.category.id===e.id}>
                    ${e.label}
                  </option>
                `)}
            </select>
          </label>
        </div>
        ${n?D`
                <div class="row wrap" style="margin-top: 12px; gap: 8px">
                  ${n.heat_source?D`<span class="badge warn">${e(`category.heat_source`)}</span>`:k}
                  <span class="muted small-text">
                    ${e(`category.profiles_line`,{energy:n.energy_profile,heat:n.heat_profile})}
                  </span>
                </div>
                <div class="muted" style="margin-top: 8px">${n.description}</div>
                <h3>${e(`category.parameters`)}</h3>
                <div class="form-grid">
                  ${Object.entries(n.parameters).map(([e,n])=>{let r=t.category.params[e]??String(n.default??``);return D`
                      <label class="field">
                        <span>${n.unit?`${n.label} (${n.unit})`:n.label}</span>
                        ${n.type===`select`?D`<select
                                class="input"
                                @change=${t=>this._setCategoryParam(e,t)}
                              >
                                ${(n.options||[]).map(e=>D`<option
                                      value=${e}
                                      ?selected=${String(r)===e}
                                    >
                                      ${e}
                                    </option>`)}
                              </select>`:D`<input
                                class="input"
                                type=${n.type===`number`||n.type===`integer`?`number`:`text`}
                                step=${n.step??`any`}
                                .value=${String(r)}
                                @input=${t=>this._setCategoryParam(e,t)}
                              />`}
                        ${n.description?D`<span class="muted small-text">${n.description}</span>`:k}
                      </label>
                    `})}
                </div>
                <h3>${e(`category.entities`)}</h3>
                <div class="form-grid">
                  ${Object.entries(n.entities).map(([n,r])=>{let i=r.purpose;return D`
                      <label class="field">
                        <span>${r.label}</span>
                        <ea-suggest-input
                          .value=${t.category.entities[n]||``}
                          .suggestions=${this._entitySuggestions(i||`any`)}
                          emptyMessage=${e(`entities.no_matches`)}
                          placeholder=${e(`category.entity_placeholder`)}
                          @value-changed=${e=>this._setCategoryEntity(n,e)}
                        ></ea-suggest-input>
                        ${r.description?D`<span class="muted small-text">${r.description}</span>`:k}
                      </label>
                    `})}
                </div>
              `:k}
      </div>
    `;return this._collapsible(e(`category.title`),r,{summary:n?.label||e(`category.none`),icon:`mdi:tag-outline`})}_renderEditor(e){let t=this.draft;if(!t)return k;let n=t.type||`table`,r=`list.type.${n}`,i=D`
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
            <ea-suggest-input
              .value=${t.organization.target_entity}
              .suggestions=${this._entitySuggestions(`any`)}
              emptyMessage=${e(`entities.no_matches`)}
              placeholder=${e(`profile.target_placeholder`)}
              @value-changed=${e=>this._setOrg(`target_entity`,e)}
            ></ea-suggest-input>
          </label>
        </div>
        <div class="muted small-text">${e(`profile.metadata_note`)}</div>
      </div>
    `;return n===`external_energy`?D`
        ${i}${a}${this._renderCategorySection(e)} ${this._renderExternalEditor(e)}
        ${this._collapsible(e(`validation.title`),this._validationCard(e),{icon:`mdi:check-decagram`})}
        ${t.id?this._collapsible(e(`history.title`),this._renderHistory(e),{icon:`mdi:history`}):k}
      `:n===`estimator`?D`
        ${i}${a}${this._renderCategorySection(e)} ${this._renderEstimatorEditor(e)}
        ${this._collapsible(e(`validation.title`),this._validationCard(e),{icon:`mdi:check-decagram`})}
        ${t.id?this._collapsible(e(`history.title`),this._renderHistory(e),{icon:`mdi:history`}):k}
      `:D`
      ${i}${a}${this._renderCategorySection(e)}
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
      ${this._collapsible(e(`validation.title`),this._validationCard(e),{icon:`mdi:check-decagram`})}
      ${this._collapsible(e(`plan.title`),D`<div class="card">${this._renderPlan(e)}</div>`,{icon:`mdi:format-list-checks`})}
      <div class="card">
        <h2>${e(`preview.title`)}</h2>
        ${this._renderPreview(e)}
      </div>
      ${this._collapsible(e(`trainer.title`),this._renderTrainer(e),{icon:`mdi:school-outline`})}
      ${t.id?this._collapsible(e(`history.title`),this._renderHistory(e),{icon:`mdi:history`}):k}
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
            <ea-suggest-input
              .value=${e.source_entity}
              .suggestions=${this._entitySuggestions(e.kind===`numeric`?`axis_numeric`:`axis_categorical`)}
              emptyMessage=${n(`axes.source_no_matches`)}
              placeholder=${n(`axes.source_placeholder`)}
              @value-changed=${e=>this._setAxisField(t,`source_entity`,e)}
            ></ea-suggest-input>
            <span class="muted small-text">${n(`axes.source_help`)}</span>
          </label>
          <label class="field">
            <span>${n(`axes.attribute`)}</span>
            <ea-suggest-input
              .value=${e.attribute}
              .suggestions=${this._attributeSuggestions(e)}
              emptyMessage=${n(`axes.attribute_no_matches`)}
              placeholder=${n(`axes.attribute_placeholder`)}
              @value-changed=${e=>this._setAxisField(t,`attribute`,e)}
            ></ea-suggest-input>
            <span class="muted small-text">${n(`axes.attribute_help`)}</span>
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
          ${e.levels.length===0?D`<div class="muted">${n(`axes.no_levels`)}</div>`:z(e.levels,(t,n)=>`${e.id}:${n}`,(r,i)=>D`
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
            ${z(t,e=>U(e.coordinate),t=>{let r=U(t.coordinate);return D`
                  <tr>
                    <td>${W(t.coordinate,n)}</td>
                    <td>
                      <input
                        class="input readings-input"
                        .value=${t.text}
                        placeholder=${e(`measurements.placeholder`)}
                        @input=${e=>this._setCellText(r,e)}
                      />
                    </td>
                    <td class="watts-cell ${t.error?`err`:``}">
                      ${t.error?e(`measurements.invalid`):t.watts===null?``:K(t.watts,2)}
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
              <strong>${W(t.coordinate,this._axisLabels())}</strong>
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
        <div class="power-value">${K(t.power_w,2)}</div>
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
                ${t.missing_corners.map(e=>D`<li>${W(e,this._axisLabels())}</li>`)}
              </ul>`:k}
      ${t.issues&&t.issues.length>0?D`<ul class="issue-list">
              ${t.issues.filter(e=>e.code!==`missing_corner`).map(e=>D`<li class="warn">${e.message}</li>`)}
            </ul>`:k}
    `:D`<div class="empty-state">${e(`preview.waiting`)}</div>`}_renderExternalEditor(e){let t=this.draft?.config;if(!t)return D``;let n=t.accounting_mode||`read_only`;return D`
      <div class="card">
        <h2>${e(`external.title`)}</h2>
        <div class="muted small-text">${e(`external.intro`)}</div>
        <div class="form-grid" style="margin-top: 12px">
          <label class="field">
            <span>${e(`external.power_entity`)}</span>
            <ea-suggest-input
              .value=${t.power_entity}
              .suggestions=${this._entitySuggestions(`power`)}
              emptyMessage=${e(`entities.no_matches`)}
              placeholder=${e(`external.power_placeholder`)}
              @value-changed=${e=>this._setDraftConfigField(`power_entity`,e)}
            ></ea-suggest-input>
            <span class="muted small-text">${e(`external.power_help`)}</span>
          </label>
          <label class="field">
            <span>${e(`external.energy_entity`)}</span>
            <ea-suggest-input
              .value=${t.energy_entity}
              .suggestions=${this._entitySuggestions(`energy`)}
              emptyMessage=${e(`entities.no_matches`)}
              placeholder=${e(`external.energy_placeholder`)}
              @value-changed=${e=>this._setDraftConfigField(`energy_entity`,e)}
            ></ea-suggest-input>
            <span class="muted small-text">${e(`external.energy_help`)}</span>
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
        ${e.map(e=>D`<li class=${e.severity===`error`?`err`:`warn`}>${e.message}</li>`)}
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
                  ${this._renderDiagnosticList(lo(t.diagnostics||{},e))}
                </div>
              `:k}
        <h3>${e(`trainer.proposals`)}</h3>
        ${this.proposals.length===0?D`<div class="empty-state">${e(`trainer.no_proposals`)}</div>`:D`${z(this.proposals,e=>e.id,t=>this._renderTrainerProposal(t,e))}`}
      </div>
    `}_renderTrainerProposal(e,t){let n=e.status===`approved`?`ok`:e.status===`rejected`?`bad`:`warn`,r=e.approved_revision?t(`trainer.approved_revision`,{base:e.base_revision,approved:e.approved_revision}):t(`trainer.base_revision`,{revision:e.base_revision});return D`
      <div class="provider-card">
        <div class="row between wrap">
          <div class="row">
            <strong>${t(`status.${e.status}`)}</strong>
            <span class="badge ${n}">${r}</span>
          </div>
          <span class="muted">${J(e.created_at)}</span>
        </div>
        <div class="muted small-text">
          ${t(`trainer.cells_background`,{cells:e.proposed_cell_count??0,background:e.background_w===null||e.background_w===void 0?`-`:K(e.background_w,2),start:J(e.period_start),end:J(e.period_end),window:e.window_seconds??`-`})}
        </div>
        ${this._renderIssues(e.issues||[],t)}
        <details>
          <summary>${t(`trainer.diagnostics`)}</summary>
          ${this._renderDiagnosticList(lo(e.diagnostics||{},t))}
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
                  ${t.accepted_parameters?e(`calibration.accepted`,{parameters:Y(t.accepted_parameters),applied_at:J(t.applied_at)}):e(`calibration.defaults`)}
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
                  ${this._renderDiagnosticList(uo(n.diagnostics||{},e))}
                </div>
              `:k}
        <h3>${e(`calibration.proposals`)}</h3>
        ${this.calibrationProposals.length===0?D`<div class="empty-state">${e(`calibration.no_proposals`)}</div>`:D`${z(this.calibrationProposals,e=>e.id,t=>this._renderCalibrationProposal(t,e))}`}
      </div>
    `}_renderCalibrationProposal(e,t){let n=e.status===`approved`?`ok`:e.status===`rejected`?`bad`:`warn`,r=e.approved_generation?t(`calibration.generation_approved`,{base:e.base_generation,approved:e.approved_generation}):t(`calibration.generation_badge`,{base:e.base_generation});return D`
      <div class="provider-card">
        <div class="row between wrap">
          <div class="row">
            <strong>${t(`status.${e.status}`)}</strong>
            <span class="badge ${n}">${r}</span>
          </div>
          <span class="muted">${J(e.created_at)}</span>
        </div>
        <div class="muted small-text">
          ${t(`calibration.current_proposed`,{current:Y(e.current_parameters||{}),proposed:Y(e.proposed_parameters||{})})}
        </div>
        ${this._renderIssues(e.issues||[],t)}
        <details>
          <summary>${t(`calibration.conditions`)}</summary>
          ${this._renderDiagnosticList(uo(e.diagnostics||{},t))}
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
                        ${e(`history.revision_line`,{revision:t.revision,effective:J(t.effective_from)})}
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
                        ${e(`history.generation_closed`,{generation:t.generation,reset_at:J(t.reset_at),kwh:G((t.total_wh||0)/1e3,4),new_generation:t.new_generation})}
                      </li>`)}
              </ul>`}
      </div>
    `}};B([I()],$.prototype,`tab`,void 0),B([I()],$.prototype,`view`,void 0),B([I()],$.prototype,`profiles`,void 0),B([I()],$.prototype,`providers`,void 0),B([I()],$.prototype,`categories`,void 0),B([I()],$.prototype,`settings`,void 0),B([I()],$.prototype,`tariff`,void 0),B([I()],$.prototype,`configSync`,void 0),B([I()],$.prototype,`overview`,void 0),B([I()],$.prototype,`automationData`,void 0),B([I()],$.prototype,`scanningAutomations`,void 0),B([I()],$.prototype,`automationBusyId`,void 0),B([I()],$.prototype,`automationFallback`,void 0),B([I()],$.prototype,`tariffJsonText`,void 0),B([I()],$.prototype,`tariffThresholdText`,void 0),B([I()],$.prototype,`reference`,void 0),B([I()],$.prototype,`residual`,void 0),B([I()],$.prototype,`reconcileStart`,void 0),B([I()],$.prototype,`reconcileEnd`,void 0),B([I()],$.prototype,`reconcileReport`,void 0),B([I()],$.prototype,`trainStart`,void 0),B([I()],$.prototype,`trainEnd`,void 0),B([I()],$.prototype,`trainWindow`,void 0),B([I()],$.prototype,`trainingResult`,void 0),B([I()],$.prototype,`trainBusy`,void 0),B([I()],$.prototype,`proposals`,void 0),B([I()],$.prototype,`calibrationInfo`,void 0),B([I()],$.prototype,`calibrationProposals`,void 0),B([I()],$.prototype,`calibrationResult`,void 0),B([I()],$.prototype,`calibrationBusy`,void 0),B([I()],$.prototype,`loading`,void 0),B([I()],$.prototype,`busy`,void 0),B([I()],$.prototype,`error`,void 0),B([I()],$.prototype,`message`,void 0),B([I()],$.prototype,`draft`,void 0),B([I()],$.prototype,`cells`,void 0),B([I()],$.prototype,`validation`,void 0),B([I()],$.prototype,`preview`,void 0),B([I()],$.prototype,`revisions`,void 0),B([I()],$.prototype,`revisionView`,void 0),B([I()],$.prototype,`generationHistory`,void 0),B([I()],$.prototype,`profileMeta`,void 0),$=B([sn(`energyaccountant-panel`)],$)})();