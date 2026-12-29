"""Small deterministic offline baselines. Parameters never enter a business response."""
from math import exp,log,sqrt
from .features import vector


def sigmoid(value):
    if value>=0: return 1/(1+exp(-value))
    exponential=exp(value); return exponential/(1+exponential)


def prior(rows):
    if not rows: return None
    return (sum(row['label'] for row in rows)+1)/(len(rows)+2)


def fit_logistic(rows,regularization,*,iterations=1200):
    if {row['label'] for row in rows}!={0,1}: raise ValueError('both_training_classes_required')
    matrix=[vector(row['features']) for row in rows]
    weights=[0.0]*len(matrix[0]); p=prior(rows); intercept=log(p/(1-p)); norm=None
    for _ in range(iterations):
        gradient=[0.0]*len(weights); bias=0.0
        for row,values in zip(rows,matrix):
            error=sigmoid(intercept+sum(w*x for w,x in zip(weights,values)))-row['label']
            bias+=error
            for index,value in enumerate(values): gradient[index]+=error*value
        gradient=[g/len(rows)+regularization*w for g,w in zip(gradient,weights)]
        bias/=len(rows); norm=sqrt(bias*bias+sum(g*g for g in gradient))
        weights=[w-.2*g for w,g in zip(weights,gradient)]; intercept-=.2*bias
        if norm<1e-6: break
    return {'type':'logistic_l2.g10.v1','weights':weights,'intercept':intercept,
        'regularization':regularization,'gradient_norm':norm}


def predict(model,rows):
    return [sigmoid(model['intercept']+sum(w*x for w,x in zip(model['weights'],vector(row['features'])))) for row in rows]


def fit_calibrator(probabilities,labels):
    if set(labels)!={0,1}: raise ValueError('both_calibration_classes_required')
    logits=[log(min(1-1e-12,max(1e-12,p))/(1-min(1-1e-12,max(1e-12,p)))) for p in probabilities]
    scale=max(1,max(abs(v) for v in logits)); xs=[v/scale for v in logits]
    slope=scale; intercept=0.0
    for _ in range(1200):
        errors=[sigmoid(slope*x+intercept)-y for x,y in zip(xs,labels)]
        a=sum(error*x for error,x in zip(errors,xs))/len(xs)+.02*(slope-scale)/(scale*scale)
        b=sum(errors)/len(xs)+.02*intercept
        slope=max(0,slope-.2*a); intercept-=.2*b
    return {'type':'monotone_platt.g10.v1','slope':slope,'intercept':intercept,'scale':scale}


def calibrate(model,probabilities):
    result=[]
    for p in probabilities:
        p=min(1-1e-12,max(1e-12,p))
        result.append(sigmoid(model['slope']*log(p/(1-p))/model['scale']+model['intercept']))
    return result
