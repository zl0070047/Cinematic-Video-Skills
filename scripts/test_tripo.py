"""Offline routing checks. No Blender, network or account needed."""
import unittest
from run import tripo_plan, asset_plans

class Routing(unittest.TestCase):
    def test_mixed(self):
        person=dict(id='official',kind='human',prompt='宋朝官员')
        horse=dict(id='horse',kind='animal',prompt='白马')
        tree=dict(id='pine',kind='plant',prompt='古松',refs=['refs/pine.png'])
        p,h=asset_plans([dict(id='S01',organic=[person,horse,tree]),dict(id='S02',organic=[tree,person])])
        self.assertEqual(p['provider'],'Tripo')
        self.assertEqual([x['shots'] for x in p['tasks']],[['S01'],['S01','S02']])
        self.assertEqual(h['tasks'][0]['shots'],['S01','S02'])
        self.assertEqual(h['tasks'][0]['model']['style'],'realistic')

    def test_style(self):
        item=dict(id='official',kind='human',prompt='官员',style='stylized')
        self.assertEqual(len(tripo_plan([dict(id='S01',organic=[item])])['tasks']),1)
        for other in (dict(item,style='typo'),dict(item,style='realistic')):
            with self.assertRaises(ValueError):
                asset_plans([dict(id='S01',organic=[item,other])])

    def test_legacy(self):
        self.assertEqual(tripo_plan([dict(id='S01',subject='航站楼')])['tasks'],[])

    def test_conflicts(self):
        x=dict(id='cat',kind='animal',prompt='猫')
        for y in (dict(x,prompt='马'),dict(x,id='CAT'),dict(x,kind='vehicle'),
                  dict(x,refs=['../foo']),dict(x,prompt='')):
            with self.assertRaises(ValueError):
                tripo_plan([dict(id='S01',organic=[x,y])])

if __name__=='__main__':unittest.main()
