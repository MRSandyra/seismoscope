import {it,expect} from 'vitest';
import {render,fireEvent,cleanup} from '@testing-library/react';
import Section from '../src/features/depth/Section';
import type {Event} from '../src/api/client';
it('keeps negative depth above zero, excludes null and synchronizes SVG selection',()=>{
 const events=[{event_id:'synthetic-negative',depth_km:-3},{event_id:'synthetic-null',depth_km:null}].map(e=>({...e,longitude:110,latitude:-8,origin_at:'2026-01-01T01:00:00Z'} as Event));
 let selected='';const result=render(<Section events={events} allEvents={events} a={[105,-6]} b={[115,-10]} width={150} selected={null} select={id=>{selected=id;}} head={Date.parse('2026-01-02T00:00:00Z')}/>);
 expect(result.getByText('1 kejadian · 1 tanpa kedalaman')).toBeTruthy();
 const circle=result.container.querySelector('circle')!;
 expect(circle.getAttribute('visibility')).toBe('visible');
 const zero=Array.from(result.container.querySelectorAll('g')).find(g=>g.querySelector('text')?.textContent==='0')!.querySelector('line')!;
 expect(Number(circle.getAttribute('cy'))).toBeLessThan(Number(zero.getAttribute('y1')));
 fireEvent.click(circle);expect(selected).toBe('synthetic-negative');cleanup();
});
