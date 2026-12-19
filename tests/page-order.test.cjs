const {test}=require('node:test');
const assert=require('node:assert/strict');
const Order=require('../src/ai_text_sharpener/web/page-order.js');

test('drag before/after targets works in both directions without changing identities',()=>{
 const ids=['a','b','c','d'];
 assert.deepEqual(Order.move(ids,'a','c',true),['b','c','a','d']);
 assert.deepEqual(Order.move(ids,'d','b'),['a','d','b','c']);
 assert.deepEqual(Order.move(ids,'b','c'),ids);
 assert.deepEqual(Order.move(ids,'a','a',true),ids);
 assert.deepEqual(ids,['a','b','c','d']);
});
test('up/down buttons are bounded and reversible',()=>{
 const ids=['a','b','c'];
 assert.deepEqual(Order.step(ids,'a',-1),ids);
 assert.deepEqual(Order.step(ids,'c',1),ids);
 assert.deepEqual(Order.step(Order.step(ids,'b',-1),'b',1),ids);
 assert.throws(()=>Order.step(ids,'missing',1));
 assert.throws(()=>Order.move(ids,'a','missing'));
});
test('batch import finds inserted pages in their original order rather than by old count',()=>{
 assert.deepEqual(Order.additions(['a','b','c'],['a','x','y','b','c']),['x','y']);
 assert.deepEqual(Order.additions([],['x','y']),['x','y']);
 assert.deepEqual(Order.additions(['a'],['a']),[]);
});
