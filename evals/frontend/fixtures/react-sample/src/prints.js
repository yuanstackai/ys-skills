export const prints = [
  { id: 'fold', title: '折线', ink: '朱红', process: '双色套印' },
  { id: 'orbit', title: '环流', ink: '靛蓝', process: '孔版印刷' },
  { id: 'shore', title: '浅滩', ink: '朱红', process: '单色叠印' }
];

export function filterPrints(items, ink) {
  return ink === '全部' ? items : items.filter(item => item.ink === ink);
}
