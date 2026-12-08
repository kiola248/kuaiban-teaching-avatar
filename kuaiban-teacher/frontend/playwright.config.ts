import {defineConfig} from '@playwright/test';
export default defineConfig({
 testDir:'./tests', fullyParallel:false, workers:1, timeout:45000,
 use:{baseURL:'http://127.0.0.1:8787',viewport:{width:1440,height:1080},
 launchOptions:{executablePath:process.env.CHROME_PATH||'C:/Program Files/Google/Chrome/Application/chrome.exe'},
 screenshot:'only-on-failure',trace:'retain-on-failure'},
 outputDir:'../runtime/browser-tests', reporter:[['list'],['json',{outputFile:'../runtime/verification/browser-results.json'}]],
});
