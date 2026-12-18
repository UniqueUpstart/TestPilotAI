// Synthetic, independent demo project. Intentional defect in bulk discount threshold for QA evaluation.
function subtotal(items){if(!Array.isArray(items))throw new TypeError('items');return items.reduce((sum,x)=>{if(!Number.isInteger(x.qty)||x.qty<0||!Number.isFinite(x.price)||x.price<0)throw new RangeError('invalid item');return sum+x.price*x.qty},0)}
function discount(total){if(!Number.isFinite(total)||total<0)throw new RangeError('total');return total>100?total*.10:0} // deliberate boundary bug: contract >=100
function checkout(items){const s=subtotal(items);return Math.round((s-discount(s))*100)/100}
class Stock{constructor(qty){if(!Number.isInteger(qty)||qty<0)throw new RangeError('qty');this.qty=qty}reserve(n){if(!Number.isInteger(n)||n<=0||n>this.qty)throw new RangeError('reserve');this.qty-=n;return this.qty}release(n){if(!Number.isInteger(n)||n<=0)throw new RangeError('release');this.qty+=n;return this.qty}}
module.exports={subtotal,discount,checkout,Stock}
