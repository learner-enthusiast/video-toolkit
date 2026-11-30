// Lets plain node import the toolkit's pure .ts layout files: extensionless imports resolve to .ts, and the
// Remotion-bound anim module is stubbed (the layout maths never calls it).
import {registerHooks} from 'node:module';
const STUB = 'data:text/javascript,export const camera=()=>({}),ease=()=>1;';
registerHooks({
  resolve(specifier, context, next) {
    if (specifier.endsWith('/anim')) return {url: STUB, shortCircuit: true};
    if (specifier.startsWith('.') && !/\.[a-z]+$/.test(specifier)) return next(`${specifier}.ts`, context);
    return next(specifier, context);
  },
});
